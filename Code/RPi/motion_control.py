import math
import time

import RPi.GPIO as GPIO

 # New pinouts for actuator control
ACT_IN1 = 23
ACT_IN2 = 24

 # New pinouts for direction control
MOTOR_IN1 = 17
MOTOR_IN2 = 27

MOTOR_ENA = 12
MOTOR_PWM_FREQUENCY = 1000
MOTOR_PWM_UPDATE_INTERVAL = 0.05

motor_pwm = None


# Configure the motor-controller GPIO pins.
def setup_gpio():
    global motor_pwm

    GPIO.setmode(GPIO.BCM)
    GPIO.setup(ACT_IN1, GPIO.OUT)
    GPIO.setup(ACT_IN2, GPIO.OUT)
    GPIO.setup(MOTOR_IN1, GPIO.OUT)
    GPIO.setup(MOTOR_IN2, GPIO.OUT)
    GPIO.setup(MOTOR_ENA, GPIO.OUT)
    motor_pwm = GPIO.PWM(MOTOR_ENA, MOTOR_PWM_FREQUENCY)
    motor_pwm.start(0)


# Drive the actuator outward.
def actuator_extend():
    GPIO.output(ACT_IN1, GPIO.HIGH)
    GPIO.output(ACT_IN2, GPIO.LOW)


# Drive the actuator inward.
def actuator_retract():
    GPIO.output(ACT_IN1, GPIO.LOW)
    GPIO.output(ACT_IN2, GPIO.HIGH)


# Stop actuator movement.
def actuator_stop():
    GPIO.output(ACT_IN1, GPIO.LOW)
    GPIO.output(ACT_IN2, GPIO.LOW)


# Start the ball motor at the requested PWM duty cycle.
def motor_run(speed=100):
    if not 0 <= speed <= 100:
        raise ValueError("Motor speed must be between 0 and 100 percent")

    GPIO.output(MOTOR_IN1, GPIO.HIGH)
    GPIO.output(MOTOR_IN2, GPIO.LOW)
    motor_pwm.ChangeDutyCycle(speed)


# Run the motor with a half-sine PWM profile for the requested duration.
def motor_run_sine(duration, stop_event=None):
    if duration <= 0:
        raise ValueError("Motor runtime must be greater than zero")

    start_time = time.monotonic()
    midpoint = duration / 2
    motor_run(0)

    try:
        while True:
            elapsed = time.monotonic() - start_time
            if stop_event is not None and stop_event.is_set():
                return True
            if elapsed >= duration:
                return False

            duty_cycle = 100 * math.sin(math.pi * elapsed / duration)
            motor_run(duty_cycle)

            next_update = min(
                elapsed + MOTOR_PWM_UPDATE_INTERVAL,
                midpoint if elapsed < midpoint else duration,
            )
            delay = min(next_update - elapsed, duration - elapsed)
            if stop_event is None:
                time.sleep(delay)
            else:
                stop_event.wait(delay)
    finally:
        motor_stop()


# Stop the ball motor.
def motor_stop():
    motor_pwm.ChangeDutyCycle(0)
    GPIO.output(MOTOR_IN1, GPIO.LOW)
    GPIO.output(MOTOR_IN2, GPIO.LOW)


# Release all GPIO resources.
def gpio_cleanup():
    global motor_pwm

    if motor_pwm is not None:
        motor_pwm.stop()
        motor_pwm = None
    GPIO.cleanup()
