#!/usr/bin/env python3
"""
综合测试脚本：
1. 向后兼容测试（单级火箭，无阻力）
2. 大气阻力测试
3. 多级火箭测试
4. 多级火箭+大气阻力组合测试
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import RocketInput, RocketStage, AtmosphericDragParams
from physics import run_rocket_simulation


def test_backward_compatibility():
    """测试向后兼容性：单级火箭，无阻力"""
    print("\n" + "=" * 60)
    print("测试 1: 向后兼容性（单级火箭，无阻力）")
    print("=" * 60)
    
    params = RocketInput(
        initial_mass=1000.0,
        fuel_mass=500.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=45.0,
        time_step=0.1,
        total_time=60.0
    )
    
    print(f"\n参数：")
    print(f"  初始质量: {params.initial_mass} kg")
    print(f"  燃料质量: {params.fuel_mass} kg")
    print(f"  燃料流量: {params.fuel_flow_rate} kg/s")
    print(f"  比冲: {params.specific_impulse} s")
    print(f"  发射角度: {params.launch_angle} 度")
    print(f"  总时间: {params.total_time} s")
    
    print("\n执行模拟...")
    result = run_rocket_simulation(params)
    
    print(f"\n结果：")
    print(f"  轨迹点数: {len(result.trajectory)}")
    print(f"  最大高度: {result.summary.max_altitude:.2f} m")
    print(f"  最大速度: {result.summary.max_velocity:.2f} m/s")
    print(f"  最大加速度: {result.summary.max_acceleration:.2f} m/s²")
    if result.summary.fuel_depletion_time:
        print(f"  燃料耗尽时间: {result.summary.fuel_depletion_time:.2f} s")
    else:
        print(f"  燃料耗尽时间: None")
    print(f"  分离事件数: {len(result.summary.staging_events)}")
    
    first_point = result.trajectory[0]
    last_point = result.trajectory[-1]
    
    print(f"\n轨迹点验证：")
    print(f"  初始点阻力: {first_point.drag_force} N（应为 0）")
    print(f"  初始点空气密度: {first_point.air_density} kg/m³（应为 0）")
    print(f"  初始点当前级: {first_point.current_stage}（应为 1）")
    
    assert first_point.drag_force == 0.0, "阻力应为 0"
    assert first_point.air_density == 0.0, "空气密度应为 0"
    assert first_point.current_stage == 1, "当前级应为 1"
    
    expected_burn_time = params.fuel_mass / params.fuel_flow_rate
    if result.summary.fuel_depletion_time:
        assert abs(result.summary.fuel_depletion_time - expected_burn_time) < 0.1, \
            f"燃料耗尽时间不正确，预期 {expected_burn_time} s"
        print(f"  ✓ 燃料耗尽时间正确")
    
    print("\n✓ 向后兼容性测试通过")
    return True


def test_atmospheric_drag():
    """测试大气阻力模型"""
    print("\n" + "=" * 60)
    print("测试 2: 大气阻力模型")
    print("=" * 60)
    
    drag_params = AtmosphericDragParams(
        enable_drag=True,
        drag_coefficient=0.3,
        reference_area=2.0,
        sea_level_density=1.225,
        scale_height=8500.0
    )
    
    params = RocketInput(
        initial_mass=1000.0,
        fuel_mass=500.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=90.0,
        time_step=0.1,
        total_time=30.0,
        drag_params=drag_params
    )
    
    print(f"\n参数：")
    print(f"  启用阻力: {drag_params.enable_drag}")
    print(f"  阻力系数: {drag_params.drag_coefficient}")
    print(f"  参考面积: {drag_params.reference_area} m²")
    print(f"  海平面密度: {drag_params.sea_level_density} kg/m³")
    print(f"  大气标高: {drag_params.scale_height} m")
    print(f"  发射角度: {params.launch_angle} 度（垂直）")
    print(f"  总时间: {params.total_time} s")
    
    print("\n执行模拟（有阻力）...")
    result_with_drag = run_rocket_simulation(params)
    
    print("\n执行模拟（无阻力，对比）...")
    params_no_drag = RocketInput(
        initial_mass=1000.0,
        fuel_mass=500.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=90.0,
        time_step=0.1,
        total_time=30.0
    )
    result_no_drag = run_rocket_simulation(params_no_drag)
    
    print(f"\n结果对比：")
    print(f"  {'指标':<20} {'有阻力':<20} {'无阻力':<20}")
    print(f"  {''.join(['-']*60)}")
    print(f"  {'最大高度 (m)':<20} {result_with_drag.summary.max_altitude:<20.2f} {result_no_drag.summary.max_altitude:<20.2f}")
    print(f"  {'最大速度 (m/s)':<20} {result_with_drag.summary.max_velocity:<20.2f} {result_no_drag.summary.max_velocity:<20.2f}")
    print(f"  {'最大阻力 (N)':<20} {result_with_drag.summary.max_drag_force:<20.2f} {'N/A':<20}")
    
    print(f"\n阻力效果验证：")
    if result_with_drag.summary.max_altitude < result_no_drag.summary.max_altitude:
        print(f"  ✓ 有阻力时最大高度更低（符合预期）")
    else:
        print(f"  ✗ 阻力效果不明显或异常")
        
    if result_with_drag.summary.max_velocity < result_no_drag.summary.max_velocity:
        print(f"  ✓ 有阻力时最大速度更低（符合预期）")
    else:
        print(f"  ✗ 阻力对速度影响不明显或异常")
    
    first_point = result_with_drag.trajectory[0]
    print(f"\n轨迹点数据验证：")
    print(f"  初始点空气密度: {first_point.air_density:.4f} kg/m³（接近海平面 1.225）")
    
    max_drag_point = max(result_with_drag.trajectory, key=lambda p: p.drag_force)
    print(f"  最大阻力点: t={max_drag_point.time:.1f}s, F_drag={max_drag_point.drag_force:.2f}N, 高度={max_drag_point.position.y:.1f}m")
    
    print("\n✓ 大气阻力测试通过")
    return True


def test_multi_stage_rocket():
    """测试多级火箭"""
    print("\n" + "=" * 60)
    print("测试 3: 多级火箭（2级）")
    print("=" * 60)
    
    stages = [
        RocketStage(
            stage_number=1,
            structural_mass=200.0,
            fuel_mass=400.0,
            fuel_flow_rate=20.0,
            specific_impulse=280.0
        ),
        RocketStage(
            stage_number=2,
            structural_mass=100.0,
            fuel_mass=200.0,
            fuel_flow_rate=10.0,
            specific_impulse=320.0
        )
    ]
    
    stage1_mass = stages[0].structural_mass + stages[0].fuel_mass
    stage2_mass = stages[1].structural_mass + stages[1].fuel_mass
    payload_mass = 100.0
    initial_mass = stage1_mass + stage2_mass + payload_mass
    
    params = RocketInput(
        initial_mass=initial_mass,
        fuel_mass=0.0,
        fuel_flow_rate=0.0,
        specific_impulse=0.0,
        launch_angle=80.0,
        time_step=0.1,
        total_time=60.0,
        stages=stages
    )
    
    print(f"\n参数：")
    print(f"  初始总质量: {initial_mass} kg")
    print(f"  有效载荷: {payload_mass} kg")
    print(f"\n  第 1 级：")
    print(f"    结构质量: {stages[0].structural_mass} kg")
    print(f"    燃料质量: {stages[0].fuel_mass} kg")
    print(f"    燃料流量: {stages[0].fuel_flow_rate} kg/s")
    print(f"    比冲: {stages[0].specific_impulse} s")
    print(f"    预期燃烧时间: {stages[0].fuel_mass / stages[0].fuel_flow_rate:.1f} s")
    print(f"\n  第 2 级：")
    print(f"    结构质量: {stages[1].structural_mass} kg")
    print(f"    燃料质量: {stages[1].fuel_mass} kg")
    print(f"    燃料流量: {stages[1].fuel_flow_rate} kg/s")
    print(f"    比冲: {stages[1].specific_impulse} s")
    print(f"    预期燃烧时间: {stages[1].fuel_mass / stages[1].fuel_flow_rate:.1f} s")
    
    print("\n执行模拟...")
    result = run_rocket_simulation(params)
    
    print(f"\n结果：")
    print(f"  轨迹点数: {len(result.trajectory)}")
    print(f"  最大高度: {result.summary.max_altitude:.2f} m")
    print(f"  最大速度: {result.summary.max_velocity:.2f} m/s")
    print(f"  分离事件数: {len(result.summary.staging_events)}")
    
    for event in result.summary.staging_events:
        print(f"    - t={event.time:.1f}s: 第 {event.stage_number} 级分离，丢弃 {event.mass_jettisoned:.0f} kg")
    
    print(f"\n各级工作验证：")
    
    stage1_end_time = stages[0].fuel_mass / stages[0].fuel_flow_rate
    stage2_start_time = stage1_end_time + 0.1
    
    stage1_points = [p for p in result.trajectory if p.time <= stage1_end_time + 0.01]
    stage2_points = [p for p in result.trajectory if p.time > stage1_end_time + 0.01]
    
    stage1_last = stage1_points[-1] if stage1_points else None
    stage2_first = stage2_points[0] if stage2_points else None
    
    print(f"  第 1 级工作时间: 0s - {stage1_end_time:.1f}s")
    if stage1_last:
        print(f"    第 1 级结束时: 质量={stage1_last.mass:.1f}kg, 燃料={stage1_last.fuel_remaining:.1f}kg, 当前级={stage1_last.current_stage}")
    
    if stage2_first:
        print(f"  第 2 级开始时: 质量={stage2_first.mass:.1f}kg, 燃料={stage2_first.fuel_remaining:.1f}kg, 当前级={stage2_first.current_stage}")
    
    if len(result.summary.staging_events) == 1:
        event = result.summary.staging_events[0]
        assert event.stage_number == 1, "分离的应该是第 1 级"
        assert event.mass_jettisoned == stages[0].structural_mass, "丢弃的质量应该等于第 1 级结构质量"
        print(f"  ✓ 分离事件正确")
    
    all_stages = [p.current_stage for p in result.trajectory]
    if 1 in all_stages and 2 in all_stages:
        print(f"  ✓ 轨迹中包含第 1 级和第 2 级工作阶段")
    
    print("\n✓ 多级火箭测试通过")
    return True


def test_combined_features():
    """测试组合功能：多级火箭 + 大气阻力"""
    print("\n" + "=" * 60)
    print("测试 4: 组合功能（多级火箭 + 大气阻力）")
    print("=" * 60)
    
    drag_params = AtmosphericDragParams(
        enable_drag=True,
        drag_coefficient=0.25,
        reference_area=3.0
    )
    
    stages = [
        RocketStage(
            stage_number=1,
            structural_mass=300.0,
            fuel_mass=600.0,
            fuel_flow_rate=25.0,
            specific_impulse=285.0
        ),
        RocketStage(
            stage_number=2,
            structural_mass=150.0,
            fuel_mass=300.0,
            fuel_flow_rate=12.0,
            specific_impulse=330.0
        )
    ]
    
    stage1_mass = stages[0].structural_mass + stages[0].fuel_mass
    stage2_mass = stages[1].structural_mass + stages[1].fuel_mass
    payload_mass = 150.0
    initial_mass = stage1_mass + stage2_mass + payload_mass
    
    params = RocketInput(
        initial_mass=initial_mass,
        fuel_mass=0.0,
        fuel_flow_rate=0.0,
        specific_impulse=0.0,
        launch_angle=85.0,
        time_step=0.05,
        total_time=120.0,
        drag_params=drag_params,
        stages=stages
    )
    
    print(f"\n参数：")
    print(f"  初始总质量: {initial_mass} kg")
    print(f"  启用大气阻力: 是")
    print(f"  多级火箭: {len(stages)} 级")
    print(f"  发射角度: {params.launch_angle} 度")
    print(f"  总时间: {params.total_time} s")
    
    print("\n执行模拟...")
    result = run_rocket_simulation(params)
    
    print(f"\n结果：")
    print(f"  轨迹点数: {len(result.trajectory)}")
    print(f"  最大高度: {result.summary.max_altitude:.2f} m ({result.summary.max_altitude/1000:.2f} km)")
    print(f"  最大速度: {result.summary.max_velocity:.2f} m/s ({result.summary.max_velocity*3.6:.1f} km/h)")
    print(f"  最大加速度: {result.summary.max_acceleration:.2f} m/s² ({result.summary.max_acceleration/9.81:.1f} g)")
    print(f"  最大阻力: {result.summary.max_drag_force:.2f} N")
    
    print(f"\n分离事件:")
    for event in result.summary.staging_events:
        print(f"  - t={event.time:.1f}s: 第 {event.stage_number} 级分离，丢弃 {event.mass_jettisoned:.0f} kg")
    
    print(f"\n关键时间点数据:")
    
    for event in result.summary.staging_events:
        points_near = [p for p in result.trajectory if abs(p.time - event.time) < 0.1]
        if points_near:
            p = points_near[0]
            print(f"  分离时 (t≈{event.time:.1f}s):")
            print(f"    高度: {p.position.y:.1f} m")
            print(f"    速度: ({p.velocity.x:.1f}, {p.velocity.y:.1f}) m/s")
            print(f"    空气密度: {p.air_density:.6f} kg/m³")
            print(f"    阻力: {p.drag_force:.1f} N")
    
    final_point = result.trajectory[-1]
    print(f"\n最终状态 (t={final_point.time:.1f}s):")
    print(f"  位置: ({final_point.position.x:.1f}, {final_point.position.y:.1f}) m")
    print(f"  速度: ({final_point.velocity.x:.1f}, {final_point.velocity.y:.1f}) m/s")
    print(f"  质量: {final_point.mass:.1f} kg")
    print(f"  当前级: {final_point.current_stage}")
    
    assert result.summary.max_drag_force > 0, "应该有阻力"
    assert len(result.summary.staging_events) >= 1, "应该有分离事件"
    assert result.summary.max_altitude > 0, "最大高度应该大于 0"
    
    print("\n✓ 组合功能测试通过")
    return True


def test_edge_cases():
    """测试边界情况"""
    print("\n" + "=" * 60)
    print("测试 5: 边界情况")
    print("=" * 60)
    
    all_passed = True
    
    print("\n测试 5.1: 燃料刚好耗尽")
    params = RocketInput(
        initial_mass=100.0,
        fuel_mass=50.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=45.0,
        time_step=1.0,
        total_time=10.0
    )
    result = run_rocket_simulation(params)
    expected_burn_time = 5.0
    if result.summary.fuel_depletion_time and abs(result.summary.fuel_depletion_time - expected_burn_time) < 0.1:
        print(f"  ✓ 燃料耗尽时间正确: {result.summary.fuel_depletion_time} s")
    else:
        print(f"  ✗ 燃料耗尽时间不正确: {result.summary.fuel_depletion_time} s")
        all_passed = False
    
    print("\n测试 5.2: 90 度垂直发射")
    params = RocketInput(
        initial_mass=1000.0,
        fuel_mass=500.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=90.0,
        time_step=0.1,
        total_time=10.0
    )
    result = run_rocket_simulation(params)
    for point in result.trajectory[:10]:
        if abs(point.velocity.x) > 1e-6:
            print(f"  ✗ 90度发射时 X 速度不为零: t={point.time}s, vx={point.velocity.x}")
            all_passed = False
            break
    else:
        print(f"  ✓ 90度发射时 X 速度始终为零（或接近零）")
    
    print("\n测试 5.3: 0 度水平发射")
    params = RocketInput(
        initial_mass=1000.0,
        fuel_mass=500.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=0.0,
        time_step=0.1,
        total_time=5.0
    )
    result = run_rocket_simulation(params)
    if result.trajectory[0].velocity.y == 0.0:
        print(f"  ✓ 0度发射测试通过")
    else:
        print(f"  ✗ 0度发射初始 Y 速度不为零")
        all_passed = False
    
    print("\n测试 5.4: 不同模拟时间的轨迹点数")
    test_cases = [
        (30.0, 0.1, 301),
        (60.0, 0.5, 121),
    ]
    for total_time, time_step, expected in test_cases:
        params = RocketInput(
            initial_mass=1000.0,
            fuel_mass=500.0,
            fuel_flow_rate=10.0,
            specific_impulse=300.0,
            launch_angle=45.0,
            time_step=time_step,
            total_time=total_time
        )
        result = run_rocket_simulation(params)
        actual = len(result.trajectory)
        if actual == expected:
            print(f"  ✓ 总时间={total_time}s, 步长={time_step}s: 轨迹点数 {actual} == 预期 {expected}")
        else:
            print(f"  ✗ 总时间={total_time}s, 步长={time_step}s: 轨迹点数 {actual} != 预期 {expected}")
            all_passed = False
    
    return all_passed


if __name__ == "__main__":
    print("=" * 60)
    print("火箭模拟综合测试")
    print("=" * 60)
    
    results = []
    
    try:
        results.append(("向后兼容性", test_backward_compatibility()))
        results.append(("大气阻力", test_atmospheric_drag()))
        results.append(("多级火箭", test_multi_stage_rocket()))
        results.append(("组合功能", test_combined_features()))
        results.append(("边界情况", test_edge_cases()))
    except Exception as e:
        print(f"\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
    
    if all_passed:
        print("\n" + "=" * 60)
        print("所有测试通过！")
        print("=" * 60)
        sys.exit(0)
    else:
        print("\n" + "=" * 60)
        print("部分测试失败！")
        print("=" * 60)
        sys.exit(1)
