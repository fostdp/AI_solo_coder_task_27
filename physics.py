import math
from typing import List, Optional
from models import (
    RocketInput,
    RocketStage,
    AtmosphericDragParams,
    TrajectoryPoint,
    Vector2D,
    SimulationParameters,
    SimulationSummary,
    SimulationData,
    StagingEvent
)


G0 = 9.81  # 标准重力加速度 m/s²


class RocketSimulation:
    def __init__(self, params: RocketInput):
        self.params = params
        self.g0 = G0
        self.drag_params = params.drag_params
        self.stages = self._prepare_stages()
        self.current_stage_index = 0
        self.staging_events: List[StagingEvent] = []
        
    def _prepare_stages(self) -> Optional[List[RocketStage]]:
        if self.params.stages is None:
            return None
        sorted_stages = sorted(self.params.stages, key=lambda s: s.stage_number)
        return sorted_stages
    
    def _is_staging_enabled(self) -> bool:
        return self.stages is not None and len(self.stages) > 0
    
    def _get_current_stage(self) -> Optional[RocketStage]:
        if not self._is_staging_enabled():
            return None
        if self.current_stage_index < len(self.stages):
            return self.stages[self.current_stage_index]
        return None
    
    def _has_more_stages(self) -> bool:
        if not self._is_staging_enabled():
            return False
        return self.current_stage_index < len(self.stages) - 1
    
    def _stage_separation(self, current_time: float, current_mass: float) -> float:
        current_stage = self._get_current_stage()
        if current_stage is None:
            return current_mass
        
        mass_jettisoned = current_stage.structural_mass
        new_mass = current_mass - mass_jettisoned
        
        self.staging_events.append(StagingEvent(
            time=current_time,
            stage_number=current_stage.stage_number,
            mass_jettisoned=mass_jettisoned
        ))
        
        self.current_stage_index += 1
        
        return new_mass
    
    def calculate_thrust(self, fuel_remaining: float) -> float:
        if self._is_staging_enabled():
            current_stage = self._get_current_stage()
            if current_stage is None:
                return 0.0
            if fuel_remaining > 0:
                return current_stage.fuel_flow_rate * current_stage.specific_impulse * self.g0
            return 0.0
        else:
            if fuel_remaining > 0:
                return self.params.fuel_flow_rate * self.params.specific_impulse * self.g0
            return 0.0
    
    def get_fuel_flow_rate(self) -> float:
        if self._is_staging_enabled():
            current_stage = self._get_current_stage()
            if current_stage is None:
                return 0.0
            return current_stage.fuel_flow_rate
        else:
            return self.params.fuel_flow_rate
    
    def calculate_air_density(self, altitude: float) -> float:
        if self.drag_params is None or not self.drag_params.enable_drag:
            return 0.0
        
        if altitude < 0:
            altitude = 0
        
        rho0 = self.drag_params.sea_level_density
        H = self.drag_params.scale_height
        
        rho = rho0 * math.exp(-altitude / H)
        return rho
    
    def calculate_drag_force(
        self, 
        velocity: Vector2D, 
        air_density: float
    ) -> tuple[float, Vector2D]:
        if self.drag_params is None or not self.drag_params.enable_drag:
            return 0.0, Vector2D(x=0.0, y=0.0)
        
        speed = math.hypot(velocity.x, velocity.y)
        
        if speed < 1e-10:
            return 0.0, Vector2D(x=0.0, y=0.0)
        
        Cd = self.drag_params.drag_coefficient
        A = self.drag_params.reference_area
        
        drag_magnitude = 0.5 * air_density * speed * speed * Cd * A
        
        drag_direction = Vector2D(
            x=-velocity.x / speed,
            y=-velocity.y / speed
        )
        
        return drag_magnitude, drag_direction
    
    def get_thrust_direction(self, velocity: Vector2D, launch_angle_rad: float) -> Vector2D:
        speed = math.hypot(velocity.x, velocity.y)
        
        if speed < 1e-10:
            return Vector2D(
                x=math.cos(launch_angle_rad),
                y=math.sin(launch_angle_rad)
            )
        else:
            return Vector2D(
                x=velocity.x / speed,
                y=velocity.y / speed
            )
    
    def calculate_acceleration(
        self, 
        thrust: float, 
        mass: float, 
        thrust_direction: Vector2D,
        drag_magnitude: float,
        drag_direction: Vector2D
    ) -> Vector2D:
        if mass <= 0:
            return Vector2D(x=0.0, y=0.0)
        
        a_thrust_x = (thrust / mass) * thrust_direction.x
        a_thrust_y = (thrust / mass) * thrust_direction.y
        
        a_drag_x = (drag_magnitude / mass) * drag_direction.x
        a_drag_y = (drag_magnitude / mass) * drag_direction.y
        
        a_gravity_y = -self.g0
        
        return Vector2D(
            x=a_thrust_x + a_drag_x,
            y=a_thrust_y + a_drag_y + a_gravity_y
        )
    
    def run(self) -> SimulationData:
        dt = self.params.time_step
        total_time = self.params.total_time
        launch_angle_rad = math.radians(self.params.launch_angle)
        
        current_time = 0.0
        current_mass = self.params.initial_mass
        
        if self._is_staging_enabled():
            first_stage = self._get_current_stage()
            if first_stage:
                current_fuel_remaining = first_stage.fuel_mass
            else:
                current_fuel_remaining = 0.0
        else:
            current_fuel_remaining = self.params.fuel_mass
        
        current_position = Vector2D(x=0.0, y=0.0)
        current_velocity = Vector2D(x=0.0, y=0.0)
        
        trajectory: List[TrajectoryPoint] = []
        fuel_depletion_time: Optional[float] = None
        
        max_altitude = 0.0
        max_speed = 0.0
        max_accel_magnitude = 0.0
        max_drag_force = 0.0
        
        current_stage = self._get_current_stage()
        current_stage_num = current_stage.stage_number if current_stage else 1
        
        initial_air_density = self.calculate_air_density(current_position.y)
        initial_thrust = self.calculate_thrust(current_fuel_remaining)
        initial_thrust_dir = self.get_thrust_direction(current_velocity, launch_angle_rad)
        initial_drag_mag, initial_drag_dir = self.calculate_drag_force(current_velocity, initial_air_density)
        initial_accel = self.calculate_acceleration(
            initial_thrust, current_mass, initial_thrust_dir,
            initial_drag_mag, initial_drag_dir
        )
        
        trajectory.append(TrajectoryPoint(
            time=current_time,
            mass=current_mass,
            position=Vector2D(x=current_position.x, y=current_position.y),
            velocity=Vector2D(x=current_velocity.x, y=current_velocity.y),
            acceleration=Vector2D(x=initial_accel.x, y=initial_accel.y),
            thrust=initial_thrust,
            fuel_remaining=current_fuel_remaining,
            drag_force=initial_drag_mag,
            air_density=initial_air_density,
            current_stage=current_stage_num
        ))
        
        while current_time < total_time - 1e-10:
            current_thrust = self.calculate_thrust(current_fuel_remaining)
            
            thrust_dir = self.get_thrust_direction(current_velocity, launch_angle_rad)
            
            air_density = self.calculate_air_density(current_position.y)
            drag_mag, drag_dir = self.calculate_drag_force(current_velocity, air_density)
            
            current_accel = self.calculate_acceleration(
                current_thrust, current_mass, thrust_dir,
                drag_mag, drag_dir
            )
            
            current_speed = math.hypot(current_velocity.x, current_velocity.y)
            current_accel_magnitude = math.hypot(current_accel.x, current_accel.y)
            
            if current_position.y > max_altitude:
                max_altitude = current_position.y
            if current_speed > max_speed:
                max_speed = current_speed
            if current_accel_magnitude > max_accel_magnitude:
                max_accel_magnitude = current_accel_magnitude
            if drag_mag > max_drag_force:
                max_drag_force = drag_mag
            
            new_velocity = Vector2D(
                x=current_velocity.x + current_accel.x * dt,
                y=current_velocity.y + current_accel.y * dt
            )
            
            new_position = Vector2D(
                x=current_position.x + new_velocity.x * dt,
                y=current_position.y + new_velocity.y * dt
            )
            
            fuel_flow_rate = self.get_fuel_flow_rate()
            fuel_consumed = fuel_flow_rate * dt
            
            if current_fuel_remaining > 0 and fuel_flow_rate > 0:
                if current_fuel_remaining >= fuel_consumed:
                    current_fuel_remaining -= fuel_consumed
                    current_mass -= fuel_consumed
                    
                    if current_fuel_remaining <= 1e-10:
                        if fuel_depletion_time is None or self._is_staging_enabled():
                            if not self._is_staging_enabled():
                                fuel_depletion_time = current_time + dt
                else:
                    if fuel_depletion_time is None or self._is_staging_enabled():
                        exact_depletion_time = current_time + (current_fuel_remaining / fuel_flow_rate)
                        if not self._is_staging_enabled():
                            fuel_depletion_time = exact_depletion_time
                    
                    current_mass -= current_fuel_remaining
                    current_fuel_remaining = 0.0
            
            if current_fuel_remaining <= 1e-10 and self._is_staging_enabled():
                if self._has_more_stages():
                    current_time_before_sep = current_time + dt
                    current_mass = self._stage_separation(current_time_before_sep, current_mass)
                    
                    next_stage = self._get_current_stage()
                    if next_stage:
                        current_fuel_remaining = next_stage.fuel_mass
                        current_stage_num = next_stage.stage_number
            
            current_time += dt
            
            next_thrust = self.calculate_thrust(current_fuel_remaining)
            next_thrust_dir = self.get_thrust_direction(new_velocity, launch_angle_rad)
            next_air_density = self.calculate_air_density(new_position.y)
            next_drag_mag, next_drag_dir = self.calculate_drag_force(new_velocity, next_air_density)
            next_accel = self.calculate_acceleration(
                next_thrust, current_mass, next_thrust_dir,
                next_drag_mag, next_drag_dir
            )
            
            trajectory.append(TrajectoryPoint(
                time=round(current_time, 6),
                mass=current_mass,
                position=Vector2D(x=round(new_position.x, 6), y=round(new_position.y, 6)),
                velocity=Vector2D(x=round(new_velocity.x, 6), y=round(new_velocity.y, 6)),
                acceleration=Vector2D(x=round(next_accel.x, 6), y=round(next_accel.y, 6)),
                thrust=next_thrust,
                fuel_remaining=current_fuel_remaining,
                drag_force=next_drag_mag,
                air_density=next_air_density,
                current_stage=current_stage_num
            ))
            
            current_position = new_position
            current_velocity = new_velocity
        
        final_position = trajectory[-1].position
        final_velocity = trajectory[-1].velocity
        
        if final_position.y > max_altitude:
            max_altitude = final_position.y
        
        sim_params = SimulationParameters(
            initial_mass=self.params.initial_mass,
            fuel_mass=self.params.fuel_mass,
            fuel_flow_rate=self.params.fuel_flow_rate,
            specific_impulse=self.params.specific_impulse,
            launch_angle=self.params.launch_angle,
            time_step=self.params.time_step,
            total_time=self.params.total_time
        )
        
        summary = SimulationSummary(
            max_altitude=round(max_altitude, 6),
            max_velocity=round(max_speed, 6),
            max_acceleration=round(max_accel_magnitude, 6),
            max_drag_force=round(max_drag_force, 6),
            fuel_depletion_time=round(fuel_depletion_time, 6) if fuel_depletion_time is not None else None,
            final_position=Vector2D(x=round(final_position.x, 6), y=round(final_position.y, 6)),
            final_velocity=Vector2D(x=round(final_velocity.x, 6), y=round(final_velocity.y, 6)),
            staging_events=self.staging_events
        )
        
        return SimulationData(
            parameters=sim_params,
            trajectory=trajectory,
            summary=summary
        )


def run_rocket_simulation(params: RocketInput) -> SimulationData:
    simulation = RocketSimulation(params)
    return simulation.run()
