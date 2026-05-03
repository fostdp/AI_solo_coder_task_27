from pydantic import BaseModel, Field
from typing import List, Optional


class Vector2D(BaseModel):
    x: float = Field(..., description="X 轴分量")
    y: float = Field(..., description="Y 轴分量")


class TrajectoryPoint(BaseModel):
    time: float = Field(..., description="时间（秒）")
    mass: float = Field(..., description="当前质量（kg）")
    position: Vector2D = Field(..., description="位置（m）")
    velocity: Vector2D = Field(..., description="速度（m/s）")
    acceleration: Vector2D = Field(..., description="加速度（m/s²）")
    thrust: float = Field(..., description="当前推力（N）")
    fuel_remaining: float = Field(..., description="剩余燃料质量（kg）")
    drag_force: float = Field(default=0.0, description="当前阻力大小（N）")
    air_density: float = Field(default=0.0, description="当前高度的空气密度（kg/m³）")
    current_stage: int = Field(default=1, description="当前工作的火箭级（从1开始）")


class RocketStage(BaseModel):
    stage_number: int = Field(..., description="火箭级编号（从1开始）", ge=1)
    structural_mass: float = Field(..., description="结构质量（燃料耗尽后丢弃的质量，kg）", ge=0)
    fuel_mass: float = Field(..., description="燃料质量（kg）", ge=0)
    fuel_flow_rate: float = Field(..., description="燃料流量（kg/s）", ge=0)
    specific_impulse: float = Field(..., description="比冲（s）", gt=0)


class AtmosphericDragParams(BaseModel):
    enable_drag: bool = Field(default=False, description="是否启用大气阻力计算")
    drag_coefficient: float = Field(default=0.3, description="阻力系数 Cd（无量纲，典型值 0.1-0.5）", gt=0)
    reference_area: float = Field(default=1.0, description="参考面积 A（m²）", gt=0)
    sea_level_density: float = Field(default=1.225, description="海平面空气密度（kg/m³）", gt=0)
    scale_height: float = Field(default=8500.0, description="大气标高（m），用于指数大气模型", gt=0)


class SimulationParameters(BaseModel):
    initial_mass: float = Field(..., description="初始总质量（kg）", gt=0)
    fuel_mass: float = Field(..., description="燃料质量（kg）", ge=0)
    fuel_flow_rate: float = Field(..., description="燃料流量（kg/s）", ge=0)
    specific_impulse: float = Field(..., description="比冲（s）", ge=0)
    launch_angle: float = Field(..., description="发射角度（度）", ge=0, le=90)
    time_step: float = Field(default=0.1, description="时间步长（s）", gt=0, le=1.0)
    total_time: float = Field(default=60.0, description="总模拟时间（s）", gt=0)


class StagingEvent(BaseModel):
    time: float = Field(..., description="分离时间（秒）")
    stage_number: int = Field(..., description="分离的火箭级编号")
    mass_jettisoned: float = Field(..., description="丢弃的质量（kg）")


class SimulationSummary(BaseModel):
    max_altitude: float = Field(..., description="最大高度（m）")
    max_velocity: float = Field(..., description="最大速度（m/s）")
    max_acceleration: float = Field(..., description="最大加速度（m/s²）")
    max_drag_force: float = Field(default=0.0, description="最大阻力（N）")
    fuel_depletion_time: Optional[float] = Field(None, description="燃料耗尽时间（秒）")
    final_position: Vector2D = Field(..., description="最终位置（m）")
    final_velocity: Vector2D = Field(..., description="最终速度（m/s）")
    staging_events: List[StagingEvent] = Field(default_factory=list, description="各级分离事件列表")


class RocketInput(SimulationParameters):
    drag_params: Optional[AtmosphericDragParams] = Field(
        default=None,
        description="大气阻力参数（不提供则不计算阻力）"
    )
    stages: Optional[List[RocketStage]] = Field(
        default=None,
        description="多级火箭参数列表（不提供则使用单级模式）"
    )


class SimulationData(BaseModel):
    parameters: SimulationParameters
    trajectory: List[TrajectoryPoint]
    summary: SimulationSummary


class SimulationResponse(BaseModel):
    success: bool
    message: str
    data: Optional[SimulationData] = None
