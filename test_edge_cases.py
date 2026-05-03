#!/usr/bin/env python3
"""
测试边界情况：
1. 90度垂直发射
2. 0度水平发射
3. 燃料刚好耗尽的情况
4. 不同的模拟时间
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import RocketInput
from physics import run_rocket_simulation


def test_90_degree_launch():
    """测试 90 度垂直发射"""
    print("\n" + "=" * 60)
    print("测试 90 度垂直发射")
    print("=" * 60)
    
    params = RocketInput(
        initial_mass=1000.0,
        fuel_mass=500.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=90.0,
        time_step=0.1,
        total_time=10.0
    )
    
    print(f"\n发射角度: {params.launch_angle} 度")
    print("执行模拟...")
    
    try:
        result = run_rocket_simulation(params)
        
        print(f"\n轨迹点数: {len(result.trajectory)}")
        print(f"最大高度: {result.summary.max_altitude:.2f} m")
        print(f"最大速度: {result.summary.max_velocity:.2f} m/s")
        
        if result.summary.fuel_depletion_time is not None:
            print(f"燃料耗尽时间: {result.summary.fuel_depletion_time:.2f} s")
        else:
            print("燃料耗尽时间: None")
        
        print("\n前5个轨迹点:")
        print("-" * 80)
        print(f"{'时间(s)':<10} {'位置X(m)':<12} {'位置Y(m)':<12} {'速度X(m/s)':<12} {'速度Y(m/s)':<12}")
        print("-" * 80)
        for point in result.trajectory[:5]:
            print(f"{point.time:<10.1f} {point.position.x:<12.2f} {point.position.y:<12.2f} {point.velocity.x:<12.2f} {point.velocity.y:<12.2f}")
        
        print("\n✓ 90 度发射测试通过（无除零错误）")
        return True
        
    except Exception as e:
        print(f"\n✗ 90 度发射测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_0_degree_launch():
    """测试 0 度水平发射"""
    print("\n" + "=" * 60)
    print("测试 0 度水平发射")
    print("=" * 60)
    
    params = RocketInput(
        initial_mass=1000.0,
        fuel_mass=500.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=0.0,
        time_step=0.1,
        total_time=10.0
    )
    
    print(f"\n发射角度: {params.launch_angle} 度")
    print("执行模拟...")
    
    try:
        result = run_rocket_simulation(params)
        
        print(f"\n轨迹点数: {len(result.trajectory)}")
        print(f"最大高度: {result.summary.max_altitude:.2f} m")
        
        print("\n前5个轨迹点:")
        print("-" * 80)
        print(f"{'时间(s)':<10} {'位置X(m)':<12} {'位置Y(m)':<12} {'速度X(m/s)':<12} {'速度Y(m/s)':<12}")
        print("-" * 80)
        for point in result.trajectory[:5]:
            print(f"{point.time:<10.1f} {point.position.x:<12.2f} {point.position.y:<12.2f} {point.velocity.x:<12.2f} {point.velocity.y:<12.2f}")
        
        print("\n✓ 0 度发射测试通过")
        return True
        
    except Exception as e:
        print(f"\n✗ 0 度发射测试失败: {e}")
        return False


def test_exact_fuel_depletion():
    """测试燃料刚好耗尽的情况"""
    print("\n" + "=" * 60)
    print("测试燃料刚好耗尽的情况")
    print("=" * 60)
    
    params = RocketInput(
        initial_mass=100.0,
        fuel_mass=50.0,
        fuel_flow_rate=10.0,
        specific_impulse=300.0,
        launch_angle=45.0,
        time_step=1.0,
        total_time=10.0
    )
    
    expected_burn_time = params.fuel_mass / params.fuel_flow_rate
    print(f"\n燃料质量: {params.fuel_mass} kg")
    print(f"燃料流量: {params.fuel_flow_rate} kg/s")
    print(f"时间步长: {params.time_step} s")
    print(f"预期耗尽时间: {expected_burn_time} s")
    print(f"燃料质量 / 时间步长 = {params.fuel_mass / (params.fuel_flow_rate * params.time_step)} 步")
    
    print("\n执行模拟...")
    
    result = run_rocket_simulation(params)
    
    print(f"\n燃料耗尽时间: {result.summary.fuel_depletion_time}")
    
    if result.summary.fuel_depletion_time is not None:
        if abs(result.summary.fuel_depletion_time - expected_burn_time) < 0.1:
            print(f"✓ 燃料耗尽时间正确: {result.summary.fuel_depletion_time:.2f} s")
            return True
        else:
            print(f"✗ 燃料耗尽时间不正确，预期: {expected_burn_time} s")
            return False
    else:
        print("✗ 燃料耗尽时间为 None，但燃料应该已耗尽")
        print(f"最终燃料: {result.trajectory[-1].fuel_remaining} kg")
        print(f"最终质量: {result.trajectory[-1].mass} kg")
        
        print("\n所有轨迹点的燃料状态:")
        for i, point in enumerate(result.trajectory):
            print(f"  t={point.time:.1f}s: fuel={point.fuel_remaining:.1f}kg, mass={point.mass:.1f}kg")
        
        return False


def test_variable_simulation_time():
    """测试不同的模拟时间"""
    print("\n" + "=" * 60)
    print("测试不同的模拟时间")
    print("=" * 60)
    
    test_cases = [
        (30.0, 0.1, 301),
        (60.0, 0.1, 601),
        (100.0, 1.0, 101),
    ]
    
    all_passed = True
    
    for total_time, time_step, expected_points in test_cases:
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
        
        actual_points = len(result.trajectory)
        
        print(f"\n总时间: {total_time} s, 步长: {time_step} s")
        print(f"  预期轨迹点数: {expected_points}")
        print(f"  实际轨迹点数: {actual_points}")
        
        if actual_points == expected_points:
            print(f"  ✓ 轨迹点数正确")
        else:
            print(f"  ✗ 轨迹点数不正确")
            all_passed = False
    
    return all_passed


if __name__ == "__main__":
    print("=" * 60)
    print("边界情况测试")
    print("=" * 60)
    
    results = []
    
    results.append(("90度发射", test_90_degree_launch()))
    results.append(("0度发射", test_0_degree_launch()))
    results.append(("燃料刚好耗尽", test_exact_fuel_depletion()))
    results.append(("可变模拟时间", test_variable_simulation_time()))
    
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
        print("\n所有测试通过！")
        sys.exit(0)
    else:
        print("\n部分测试失败！")
        sys.exit(1)
