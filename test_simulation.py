#!/usr/bin/env python3
"""
测试火箭模拟计算模块
"""

import sys
import os

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import RocketInput
from physics import run_rocket_simulation


def test_basic_simulation():
    """
    测试基本的火箭模拟
    """
    print("=" * 60)
    print("测试火箭推力与轨道计算 API")
    print("=" * 60)
    
    # 创建测试参数
    # 一个典型的探空火箭参数
    params = RocketInput(
        initial_mass=1000.0,      # 初始总质量 1000 kg
        fuel_mass=500.0,           # 燃料质量 500 kg
        fuel_flow_rate=10.0,       # 燃料流量 10 kg/s
        specific_impulse=300.0,    # 比冲 300 s
        launch_angle=45.0,         # 发射角度 45 度
        time_step=0.1,             # 时间步长 0.1 s
        total_time=60.0            # 总时间 60 s
    )
    
    print("\n输入参数:")
    print(f"  初始总质量: {params.initial_mass} kg")
    print(f"  燃料质量: {params.fuel_mass} kg")
    print(f"  燃料流量: {params.fuel_flow_rate} kg/s")
    print(f"  比冲: {params.specific_impulse} s")
    print(f"  发射角度: {params.launch_angle} 度")
    print(f"  时间步长: {params.time_step} s")
    print(f"  总时间: {params.total_time} s")
    
    # 计算预期的燃料耗尽时间
    expected_burn_time = params.fuel_mass / params.fuel_flow_rate
    print(f"\n预期燃料耗尽时间: {expected_burn_time} s")
    
    # 执行模拟
    print("\n执行模拟...")
    result = run_rocket_simulation(params)
    
    # 打印结果摘要
    print("\n" + "=" * 60)
    print("模拟结果摘要")
    print("=" * 60)
    
    print(f"\n轨迹点数: {len(result.trajectory)}")
    
    print("\n统计数据:")
    print(f"  最大高度: {result.summary.max_altitude:.2f} m ({result.summary.max_altitude/1000:.2f} km)")
    print(f"  最大速度: {result.summary.max_velocity:.2f} m/s ({result.summary.max_velocity*3.6:.2f} km/h)")
    print(f"  最大加速度: {result.summary.max_acceleration:.2f} m/s² ({result.summary.max_acceleration/9.81:.2f} g)")
    
    if result.summary.fuel_depletion_time is not None:
        print(f"  燃料耗尽时间: {result.summary.fuel_depletion_time:.2f} s")
    else:
        print("  燃料未耗尽")
    
    print(f"\n最终状态:")
    print(f"  位置: ({result.summary.final_position.x:.2f}, {result.summary.final_position.y:.2f}) m")
    print(f"  速度: ({result.summary.final_velocity.x:.2f}, {result.summary.final_velocity.y:.2f}) m/s")
    
    # 打印前10个和后10个轨迹点
    print("\n" + "=" * 60)
    print("轨迹数据示例（前5个和后5个点）")
    print("=" * 60)
    
    print("\n前5个点:")
    print("-" * 80)
    print(f"{'时间(s)':<10} {'质量(kg)':<10} {'位置(m)':<25} {'速度(m/s)':<25} {'燃料(kg)':<10}")
    print("-" * 80)
    for point in result.trajectory[:5]:
        pos_str = f"({point.position.x:.1f}, {point.position.y:.1f})"
        vel_str = f"({point.velocity.x:.1f}, {point.velocity.y:.1f})"
        print(f"{point.time:<10.1f} {point.mass:<10.1f} {pos_str:<25} {vel_str:<25} {point.fuel_remaining:<10.1f}")
    
    print("\n后5个点:")
    print("-" * 80)
    print(f"{'时间(s)':<10} {'质量(kg)':<10} {'位置(m)':<25} {'速度(m/s)':<25} {'燃料(kg)':<10}")
    print("-" * 80)
    for point in result.trajectory[-5:]:
        pos_str = f"({point.position.x:.1f}, {point.position.y:.1f})"
        vel_str = f"({point.velocity.x:.1f}, {point.velocity.y:.1f})"
        print(f"{point.time:<10.1f} {point.mass:<10.1f} {pos_str:<25} {vel_str:<25} {point.fuel_remaining:<10.1f}")
    
    # 物理验证
    print("\n" + "=" * 60)
    print("物理验证")
    print("=" * 60)
    
    # 检查初始质量
    assert result.trajectory[0].mass == params.initial_mass, "初始质量错误"
    print("✓ 初始质量正确")
    
    # 检查初始燃料
    assert result.trajectory[0].fuel_remaining == params.fuel_mass, "初始燃料错误"
    print("✓ 初始燃料正确")
    
    # 检查初始位置
    assert result.trajectory[0].position.x == 0, "初始X位置错误"
    assert result.trajectory[0].position.y == 0, "初始Y位置错误"
    print("✓ 初始位置正确")
    
    # 检查初始速度
    assert result.trajectory[0].velocity.x == 0, "初始X速度错误"
    assert result.trajectory[0].velocity.y == 0, "初始Y速度错误"
    print("✓ 初始速度正确")
    
    # 检查燃料耗尽后的质量
    final_point = result.trajectory[-1]
    if result.summary.fuel_depletion_time is not None:
        expected_final_mass = params.initial_mass - params.fuel_mass
        assert abs(final_point.mass - expected_final_mass) < 0.1, "最终质量错误"
        print("✓ 最终质量正确")
        assert final_point.fuel_remaining == 0, "最终燃料应为0"
        print("✓ 最终燃料为0")
    
    print("\n" + "=" * 60)
    print("所有测试通过！")
    print("=" * 60)
    
    return True


if __name__ == "__main__":
    try:
        test_basic_simulation()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
