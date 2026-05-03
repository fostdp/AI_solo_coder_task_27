from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models import RocketInput, SimulationResponse, RocketStage, AtmosphericDragParams
from physics import run_rocket_simulation

app = FastAPI(
    title="火箭推力与轨道计算 API",
    description="基于理想火箭方程、重力转弯模型、大气阻力模型和多级火箭分离的火箭轨迹模拟 API",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "name": "火箭推力与轨道计算 API",
        "version": "2.0.0",
        "features": [
            "理想火箭方程",
            "重力转弯模型",
            "大气阻力模型（指数大气）",
            "多级火箭分离"
        ],
        "endpoints": {
            "POST /api/simulate": "执行火箭轨迹模拟",
            "GET /health": "健康检查"
        }
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


def validate_staging_params(params: RocketInput):
    if params.stages is None or len(params.stages) == 0:
        return
    
    stage_numbers = [s.stage_number for s in params.stages]
    if len(stage_numbers) != len(set(stage_numbers)):
        raise HTTPException(
            status_code=400,
            detail="多级火箭的 stage_number 不能重复"
        )
    
    total_structural_mass = sum(s.structural_mass for s in params.stages)
    total_fuel_mass = sum(s.fuel_mass for s in params.stages)
    total_stage_mass = total_structural_mass + total_fuel_mass
    
    if total_stage_mass > params.initial_mass + 1e-10:
        raise HTTPException(
            status_code=400,
            detail=f"各级总质量（{total_stage_mass} kg）不能大于初始总质量（{params.initial_mass} kg）"
        )
    
    for stage in params.stages:
        if stage.fuel_mass > 0 and stage.fuel_flow_rate <= 0:
            raise HTTPException(
                status_code=400,
                detail=f"第 {stage.stage_number} 级有燃料时，燃料流量必须大于0"
            )


def validate_drag_params(params: RocketInput):
    if params.drag_params is None:
        return
    
    if params.drag_params.enable_drag:
        if params.drag_params.drag_coefficient <= 0:
            raise HTTPException(
                status_code=400,
                detail="阻力系数必须大于0"
            )
        if params.drag_params.reference_area <= 0:
            raise HTTPException(
                status_code=400,
                detail="参考面积必须大于0"
            )
        if params.drag_params.sea_level_density <= 0:
            raise HTTPException(
                status_code=400,
                detail="海平面空气密度必须大于0"
            )
        if params.drag_params.scale_height <= 0:
            raise HTTPException(
                status_code=400,
                detail="大气标高必须大于0"
            )


@app.post("/api/simulate", response_model=SimulationResponse)
async def simulate_rocket(params: RocketInput):
    """
    执行火箭轨迹模拟
    
    基于理想火箭方程、重力转弯模型、大气阻力模型和多级火箭分离，计算指定时间内的轨迹数据。
    
    ## 基本参数说明
    - **initial_mass**: 初始总质量（kg），必须大于0
    - **fuel_mass**: 燃料质量（kg），必须大于等于0（单级模式使用，多级模式忽略）
    - **fuel_flow_rate**: 燃料流量（kg/s），必须大于等于0（单级模式使用，多级模式忽略）
    - **specific_impulse**: 比冲（s），必须大于0（单级模式使用，多级模式忽略）
    - **launch_angle**: 发射角度（度），范围 0-90
    - **time_step**: 时间步长（s），默认 0.1，范围 0-1
    - **total_time**: 总模拟时间（s），默认 60
    
    ## 大气阻力参数（drag_params，可选）
    - **enable_drag**: 是否启用大气阻力计算，默认 false
    - **drag_coefficient**: 阻力系数 Cd（无量纲，典型值 0.1-0.5），默认 0.3
    - **reference_area**: 参考面积 A（m²），默认 1.0
    - **sea_level_density**: 海平面空气密度（kg/m³），默认 1.225
    - **scale_height**: 大气标高（m），用于指数大气模型，默认 8500
    
    大气阻力公式：F_drag = 0.5 * ρ * v² * Cd * A
    空气密度随高度变化（指数大气模型）：ρ(h) = ρ0 * exp(-h/H)
    
    ## 多级火箭参数（stages，可选）
    如果提供 stages 列表，则使用多级模式，忽略基本参数中的 fuel_mass、fuel_flow_rate、specific_impulse。
    
    每级参数：
    - **stage_number**: 火箭级编号（从1开始，按顺序执行）
    - **structural_mass**: 结构质量（燃料耗尽后丢弃的质量，kg）
    - **fuel_mass**: 该级燃料质量（kg）
    - **fuel_flow_rate**: 该级燃料流量（kg/s）
    - **specific_impulse**: 该级比冲（s）
    
    分离逻辑：当前级燃料耗尽后，丢弃该级结构质量，下一级点火（如果有）。
    
    ## 物理模型
    1. **理想火箭方程**: F = m_dot * Isp * g0
    2. **重力转弯模型**: 推力方向随速度方向变化（零攻角）
    3. **大气阻力模型**: 指数大气模型 + 阻力公式
    4. **数值积分**: 欧拉法
    5. **重力加速度**: 9.81 m/s²（恒定）
    
    ## 返回
    包含指定时间内所有时间点的轨迹数据，以及模拟摘要。
    轨迹点数量 = floor(total_time / time_step) + 1
    
    每个轨迹点包含：
    - time: 时间（s）
    - mass: 当前质量（kg）
    - position: 位置（x, y）（m）
    - velocity: 速度（vx, vy）（m/s）
    - acceleration: 加速度（ax, ay）（m/s²）
    - thrust: 当前推力（N）
    - fuel_remaining: 剩余燃料（kg）
    - drag_force: 阻力大小（N）
    - air_density: 当前高度空气密度（kg/m³）
    - current_stage: 当前工作的火箭级
    """
    try:
        if params.stages is None or len(params.stages) == 0:
            if params.fuel_mass > params.initial_mass:
                raise HTTPException(
                    status_code=400,
                    detail="燃料质量不能大于初始总质量"
                )
            
            if params.fuel_mass > 0 and params.fuel_flow_rate <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="有燃料时，燃料流量必须大于0"
                )
        
        validate_staging_params(params)
        validate_drag_params(params)
        
        simulation_data = run_rocket_simulation(params)
        
        extra_info = ""
        if params.stages and len(params.stages) > 0:
            extra_info += f"，多级火箭（{len(params.stages)}级）"
        if params.drag_params and params.drag_params.enable_drag:
            extra_info += "，启用大气阻力"
        
        return SimulationResponse(
            success=True,
            message=f"模拟完成，共 {len(simulation_data.trajectory)} 个时间点{extra_info}",
            data=simulation_data
        )
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"模拟过程中发生错误: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
