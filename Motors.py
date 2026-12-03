"""
# Motors.py
# Implementation of classes to drive different types of motors including
# stepper motors (A4988 and DRV8833 H-bridge), servos, cooling fans, and
# DC motors (L293N/L298N and DRV8833 H-bridge).
# Author: Arijit Sengupta
"""

from machine import Pin, PWM
from time import sleep
from Log import *

class Motor:
    """
    A Motor superclass just to keep things together if we need to
    Currently simply stores the main pin (some motors take multiple pins)
    and a name for the motor.
    """
    
    def __init__(self, pin, name='Unnamed Motor'):
        self._pin = pin
        self._name = name


class BaseStepper(Motor):
    """
    Base class for bipolar stepper motor drivers sharing angle, rotation, and
    continuous spin logic. Subclasses must implement `_step_once(direction, delay)`.

    Parameters:
    ----------
    pin : int
        Primary GPIO pin associated with the stepper driver
    name : str, optional
        Friendly name for logging (default: 'Unnamed Stepper')
    steps_per_rev : int, optional
        Effective steps per full 360-degree revolution (default: 200)
    step_delay : float, optional
        Delay in seconds per step during angle/rotate moves (default: 0.01)

    Examples:
    ---------
    1. Subclass `BaseStepper` and implement `_step_once(self, direction, delay)`
    2. Use `setAngle(90)`, `rotate(-45)`, or `spin(times=2, direction=-1)`
    """

    def __init__(self, pin, name='Unnamed Stepper', steps_per_rev=200, step_delay=0.01):
        if steps_per_rev <= 0:
            raise ValueError("steps_per_rev must be greater than 0")
        super().__init__(pin, name)
        self._steps_per_rev = steps_per_rev
        self._step_delay = step_delay
        self._curPos = 0
        self._running = False

    def _step_once(self, direction, delay):
        raise NotImplementedError("Subclasses must implement _step_once()")

    def setAngle(self, angle):
        """
        Set the stepper angle to a value in degrees. Technically can be any
        number; values greater than 360 cause multiple rotations.

        Parameters:
        ----------
        angle : int or float
            Target absolute angle in degrees

        Examples:
        ---------
        1. `stepper.setAngle(90)`
        2. `stepper.setAngle(0)`
        """

        Log.i(f"Setting angle of {self._name} to {angle}")
        self.rotate(angle - self._curPos)
        self._running = False

    def rotate(self, angle):
        """
        Rotate the stepper by a relative angle in degrees. Positive values
        rotate clockwise; negative values rotate anti-clockwise.

        Parameters:
        ----------
        angle : int or float
            Relative angle to rotate in degrees

        Examples:
        ---------
        1. `stepper.rotate(90)`
        2. `stepper.rotate(-45)`
        """

        Log.i(f"Rotating {self._name} by {angle} degrees")
        deg_per_step = 360.0 / self._steps_per_rev
        numsteps = round(float(angle) / deg_per_step)
        step_dir = -1 if numsteps < 0 else 1
        numsteps = abs(numsteps)

        for _ in range(numsteps):
            self._step_once(step_dir, self._step_delay)

        self._curPos = self._curPos + angle
        self._running = False

    def spin(self, times=1, direction=1, speed=0):
        """
        Make the stepper spin at a certain speed. Note that this is a blocking
        call until the requested number of rotations is reached.

        Parameters:
        ----------
        times : int, optional
            Number of full rotations (0 spins indefinitely until stopped) (default: 1)
        direction : int, optional
            1 for clockwise, -1 (or 0) for anti-clockwise (default: 1)
        speed : float, optional
            Extra delay in seconds between steps; 0 is fastest (default: 0)

        Examples:
        ---------
        1. `stepper.spin(times=2, direction=1, speed=0)`
        2. `stepper.spin(times=1, direction=-1, speed=0.005)`
        """

        step_dir = 1 if direction > 0 else -1
        self._running = True
        self._curPos = self._curPos % 360  # Let's forget higher spin positions
        deg_per_step = 360.0 / self._steps_per_rev
        n = 0

        Log.i(f"Spinning {self._name} {'clockwise' if step_dir == 1 else 'anti-clockwise'} {times} times at speed {speed} ")
        while self._running and (times == 0 or n < times):
            n = n + 1
            for _ in range(self._steps_per_rev):
                self._step_once(step_dir, 0.001 + speed)
                self._curPos = (self._curPos + deg_per_step * step_dir) % 360
                if not self._running:
                    break
        Log.i(f"Stopped spinning {self._name}")


class Stepper(BaseStepper):
    """
    A stepper motor is a powerful precision motor that can be controlled to 
    any angle (0-360). Usually requires a lot more power than what the
    Pico can deliver so will most likely need a separate power supply.
    Also requires a separate stepper motor driver since the current requirements
    are also higher than what the Pico can deliver.

    Different drivers exist - Wokwi supports the A4988 motor driver so 
    that is what I am implementing here.

    Parameters:
    ----------
    steppin : int, optional
        GPIO pin connected to A4988 STEP input (default: 27)
    dirpin : int, optional
        GPIO pin connected to A4988 DIR input (default: 26)
    name : str, optional
        Friendly name for logging (default: 'Unnamed Stepper')
    steps_per_rev : int, optional
        Full steps per revolution for the motor (default: 200)
    step_delay : float, optional
        Delay in seconds per step during angle/rotate moves (default: 0.01)

    Examples:
    ---------
    1. `s = Stepper(steppin=27, dirpin=26, name='A4988')`
    2. `s.setAngle(180)`
    """

    def __init__(self, steppin=27, dirpin=26, *, name='Unnamed Stepper', steps_per_rev=200, step_delay=0.01):
        """
        For a stepper driven by A4988, we need two inputs - step and dir
        Technically there are 2 additional ones - reset and sleep but
        we are not using them here.
        """

        super().__init__(steppin, name=name, steps_per_rev=steps_per_rev, step_delay=step_delay)
        self._dirpin = dirpin
        self._step = Pin(steppin, Pin.OUT)
        self._dir = Pin(dirpin, Pin.OUT)

    def _step_once(self, direction, delay):
        self._dir.value(1 if direction > 0 else 0)
        self._step.value(1)
        sleep(delay)
        self._step.value(0)


class DRV8833Stepper(BaseStepper):
    """
    Bipolar stepper motor driver using a DRV8833 (or pin-compatible TB6612)
    dual H-bridge breakout board.

    Pinout mapping on the breakout board:
    - `AIN1`, `AIN2` -> Coil A outputs (`AO1`, `AO2`)
    - `BIN1`, `BIN2` -> Coil B outputs (`BO1`, `BO2`)
    - `STBY` (optional, active-HIGH) -> tie to 3.3V if `stby_pin=None`

    Note: `steps_per_rev` specifies the motor's rated full steps per revolution
    (e.g., 200 for a 1.8-degree motor); it is automatically doubled when
    `mode='half'` is selected. Coils remain energized after moves for holding
    torque until `release()` or `sleep()` is called.

    Parameters:
    ----------
    ain1 : int
        GPIO pin connected to AIN1
    ain2 : int
        GPIO pin connected to AIN2
    bin1 : int
        GPIO pin connected to BIN1
    bin2 : int
        GPIO pin connected to BIN2
    stby_pin : int or Pin, optional
        GPIO pin (or Pin object) connected to STBY (default: None)
    name : str, optional
        Friendly name for logging (default: 'Unnamed DRV8833 Stepper')
    steps_per_rev : int, optional
        Motor's rated full steps per revolution (default: 200)
    mode : str, optional
        Stepping mode: 'full' (2-phase), 'half', or 'wave' (default: 'full')
    step_delay : float, optional
        Delay in seconds between steps for angle/rotate moves (default: 0.01)

    Examples:
    ---------
    1. `stepper = DRV8833Stepper(2, 3, 4, 5, stby_pin=6, mode='full')`
    2. `stepper.rotate(90); stepper.release()`
    """

    MODE_FULL = 'full'
    MODE_WAVE = 'wave'
    MODE_HALF = 'half'

    _SEQUENCES = {
        MODE_FULL: (
            (1, 0, 1, 0),
            (0, 1, 1, 0),
            (0, 1, 0, 1),
            (1, 0, 0, 1),
        ),
        MODE_WAVE: (
            (1, 0, 0, 0),
            (0, 0, 1, 0),
            (0, 1, 0, 0),
            (0, 0, 0, 1),
        ),
        MODE_HALF: (
            (1, 0, 0, 0),
            (1, 0, 1, 0),
            (0, 0, 1, 0),
            (0, 1, 1, 0),
            (0, 1, 0, 0),
            (0, 1, 0, 1),
            (0, 0, 0, 1),
            (1, 0, 0, 1),
        ),
    }

    def __init__(self, ain1, ain2, bin1, bin2, stby_pin=None, *,
                 name='Unnamed DRV8833 Stepper', steps_per_rev=200,
                 mode='full', step_delay=0.01):
        mode = mode.lower()
        if mode not in self._SEQUENCES:
            raise ValueError(f"Invalid step mode: {mode}. Expected 'full', 'half', or 'wave'.")
        if steps_per_rev <= 0:
            raise ValueError("steps_per_rev must be greater than 0")

        effective_steps = steps_per_rev * 2 if mode == self.MODE_HALF else steps_per_rev
        super().__init__(ain1, name=name, steps_per_rev=effective_steps, step_delay=step_delay)

        self._rated_steps_per_rev = steps_per_rev
        self._mode = mode
        self._sequence = self._SEQUENCES[mode]
        self._step_index = 0
        self._asleep = False

        self._pins = (
            Pin(ain1, Pin.OUT),
            Pin(ain2, Pin.OUT),
            Pin(bin1, Pin.OUT),
            Pin(bin2, Pin.OUT),
        )
        self._apply_step((0, 0, 0, 0))

        if stby_pin is None:
            self._stby = None
        elif isinstance(stby_pin, Pin):
            self._stby = stby_pin
        else:
            self._stby = Pin(stby_pin, Pin.OUT)

        if self._stby is not None:
            self._stby.value(1)

    def _apply_step(self, state):
        for pin, val in zip(self._pins, state):
            pin.value(val)

    def _step_once(self, direction, delay):
        if self._asleep or (self._stby is not None and not self._stby.value()):
            self.wake()
        self._step_index = (self._step_index + (1 if direction > 0 else -1)) % len(self._sequence)
        self._apply_step(self._sequence[self._step_index])
        sleep(delay)

    def release(self):
        """
        De-energize all stepper coils (coast) without putting the driver chip
        to sleep.

        Examples:
        ---------
        1. `stepper.release()`
        """

        Log.i(f"Releasing coils on {self._name}")
        self._apply_step((0, 0, 0, 0))

    def sleep(self):
        """
        Release stepper coils and pull STBY LOW to put the DRV8833 into
        low-power standby mode (if `stby_pin` is configured).

        Examples:
        ---------
        1. `stepper.sleep()`
        """

        Log.i(f"Putting {self._name} to sleep")
        self._apply_step((0, 0, 0, 0))
        if self._stby is not None:
            self._stby.value(0)
        else:
            Log.w(f"{self._name} has no stby_pin configured; coils released only")
        self._asleep = True

    def wake(self):
        """
        Pull STBY HIGH to wake the DRV8833 from standby mode and wait for
        the driver wake-up interval (1 ms).

        Examples:
        ---------
        1. `stepper.wake()`
        """

        Log.i(f"Waking {self._name}")
        if self._stby is not None:
            self._stby.value(1)
            sleep(0.001)
        self._asleep = False

class Servo(Motor):
    def __init__(self, pin, name='Unnamed Servo'):
        super().__init__(pin, name)
        self._pwm = PWM(Pin(self._pin))
        self._pwm.freq(50)
        self._curPos = -1 # Initially position is unknown

    def setAngle(self, angle):
        """
        set the servo angle to something between 0 and 180
        Anything less than 0 will be treated as 0, anything
        more will be treated as 180

        Note for Wokwi:
        Wokwi has 0 at 1500 duty, 180 at 8000 duty
        So duty = int((8000-1500)*float(angle)/180.0)
        """

        if angle < 0:
            angle = 0
        if angle > 180:
            angle = 180
        
        Log.i(f"Setting angle of {self._name} to {angle}")
        duty = int((8000-1500)*float(angle)/180.0)+1500
        self._pwm.duty_u16(duty)
        self._curPos = angle

    def rotate(self, angle):
        """
        Rotate the servo by a certain angle.
        positive will be clockwise, negative will be anti-clockwise
        Rotating below 0 will set it to 0
        First rotation will set to 90, unless an angle is set before
        """

        Log.i(f"Rotating {self._name} by {angle} degrees")  
        if self._curPos < 0:
            self.setAngle(90)
        else:
            self.setAngle(self._curPos + angle)
        
class CoolingFan(Motor):
    """
    A simple DC Motor that only needs a PWM line to control speed.
    Typically CPU cooling fans that come with 3 pins with an internal
    driver. Connect Red and Black to power, and data pin to any GPIO
    pin on the Pico.
    """
    def __init__(self, enable_pin = 0, name="Fan", min_duty=0, max_duty=65535):
        super().__init__(enable_pin, name)
        self.enable_pin = PWM(Pin(enable_pin))
        self.enable_pin.freq(1000)
        self.min_duty = min_duty
        self.max_duty = max_duty
    
    def run(self, speed):
        Log.i(f"Running fan {self._name} at speed {speed}")
        self.speed = speed
        self.enable_pin.duty_u16(self.duty_cycle(self.speed))
        
    def stop(self):
        Log.i(f"Stopping fan {self._name}")
        self.run(0)
        
    def duty_cycle(self, speed):
        if speed <= 0 or speed > 100:
            duty_cycle = 0
        else:
            duty_cycle = int(self.min_duty + (self.max_duty - self.min_duty) * (speed / 100))
        return duty_cycle
    
# Rui Santos & Sara Santos - Random Nerd Tutorials
# Complete project details at https://RandomNerdTutorials.com/raspberry-pi-pico-dc-motor-micropython/

class DCMotor(CoolingFan):
    """
    Implements a standard DC motor with 2 pins that can be controlled
    for bidirectional controllable velocities. Typically the enable_pin is used for
    PWM control of the speed, and the forward_pin and backward_pin are used for
    controlling the direction of the motor.

    Direction can also be controlled using a single pin by using the enable_pin
    for PWM and setting the forward_pin to 1 or 0 to control direction. In this case,
    use None for backward_pin.

    Needs to use a driver chip like L293N or L298N to function correctly.
    """
    
    def __init__(self, enable_pin = 0, name="DCMotor", forward_pin = 1, backward_pin=None, min_duty=15000, max_duty=65535):
        super().__init__(enable_pin, name, min_duty, max_duty)
        self.pin1 = Pin(forward_pin, Pin.OUT)
        if backward_pin is None:
            self.pin2 = None
        else:
            self.pin2 = Pin(backward_pin, Pin.OUT)

    def forward(self, speed=100):
        """ Spin motor forward at a percent speed (max:100)"""
        
        Log.i(f"Moving {self._name} forward at speed {speed}")
        self.speed = speed
        self.pin1.value(1)
        if self.pin2 is not None:
            self.pin2.value(0)
        self.enable_pin.duty_u16(self.duty_cycle(self.speed))

    def backwards(self, speed=100):
        """ Spin motor backwards at a percent speed (max:100) """
        
        Log.i(f"Moving {self._name} backwards at speed {speed}")
        self.speed = speed
        self.pin1.value(0)
        if self.pin2 is not None:
            self.pin2.value(1)
        self.enable_pin.duty_u16(self.duty_cycle(self.speed))

    def stop(self):
        """ Stop spinning the motor """
        
        Log.i(f"Stopping {self._name}")
        self.enable_pin.duty_u16(0)
        self.pin1.value(0)
        if self.pin2 is not None:
            self.pin2.value(0)


class DRV8833DCMotor(Motor):
    """
    Single DC motor channel driven by a DRV8833 (or pin-compatible TB6612)
    dual H-bridge breakout board. Unlike L293N/L298N drivers, the DRV8833
    accepts PWM signals directly on its `IN1`/`IN2` pins without a separate
    enable pin.

    To drive two independent DC motors from one DRV8833 board, instantiate two
    `DRV8833DCMotor` objects — one for channel A (`AIN1`, `AIN2`) and one for
    channel B (`BIN1`, `BIN2`) — passing the same shared `Pin` object (or
    `stby_pin=None` if `STBY` is tied to 3.3V) so neither instance disables
    the other unexpectedly.

    Parameters:
    ----------
    in1_pin : int
        GPIO pin connected to AIN1 (or BIN1)
    in2_pin : int
        GPIO pin connected to AIN2 (or BIN2)
    stby_pin : int or Pin, optional
        GPIO pin (or shared Pin object) connected to STBY (default: None)
    name : str, optional
        Friendly name for logging (default: 'DRV8833 DCMotor')
    min_duty : int, optional
        Minimum 16-bit PWM duty cycle for non-zero speed (default: 15000)
    max_duty : int, optional
        Maximum 16-bit PWM duty cycle at 100% speed (default: 65535)
    freq : int, optional
        PWM frequency in Hz (default: 1000)

    Examples:
    ---------
    1. `stby = Pin(6, Pin.OUT); mA = DRV8833DCMotor(2, 3, stby, name='Left'); mB = DRV8833DCMotor(4, 5, stby, name='Right')`
    2. `mA.forward(75); mA.brake(); mA.stop()`
    """

    def __init__(self, in1_pin, in2_pin, stby_pin=None, *,
                 name='DRV8833 DCMotor', min_duty=15000, max_duty=65535, freq=1000):
        super().__init__(in1_pin, name)
        self._in1 = PWM(Pin(in1_pin))
        self._in1.freq(freq)
        self._in1.duty_u16(0)

        self._in2 = PWM(Pin(in2_pin))
        self._in2.freq(freq)
        self._in2.duty_u16(0)

        self.min_duty = min_duty
        self.max_duty = max_duty
        self.speed = 0
        self._asleep = False

        if stby_pin is None:
            self._stby = None
        elif isinstance(stby_pin, Pin):
            self._stby = stby_pin
        else:
            self._stby = Pin(stby_pin, Pin.OUT)

        if self._stby is not None:
            self._stby.value(1)

    def duty_cycle(self, speed):
        """
        Convert a percentage speed (0 to 100) into a 16-bit PWM duty cycle
        scaled between `min_duty` and `max_duty`.

        Parameters:
        ----------
        speed : int or float
            Desired speed percentage (<= 0 returns 0; >= 100 returns max_duty)

        Examples:
        ---------
        1. `duty = motor.duty_cycle(50)`
        """

        if speed <= 0:
            return 0
        if speed >= 100:
            return int(self.max_duty)
        return int(self.min_duty + (self.max_duty - self.min_duty) * (speed / 100))

    def forward(self, speed=100):
        """
        Spin the motor forward at the given percentage speed (0 to 100).

        Parameters:
        ----------
        speed : int or float, optional
            Speed percentage from 0 to 100 (default: 100)

        Examples:
        ---------
        1. `motor.forward(80)`
        """

        if self._asleep or (self._stby is not None and not self._stby.value()):
            self.wake()
        Log.i(f"Moving {self._name} forward at speed {speed}")
        self.speed = speed
        self._in2.duty_u16(0)
        self._in1.duty_u16(self.duty_cycle(speed))

    def backwards(self, speed=100):
        """
        Spin the motor backwards at the given percentage speed (0 to 100).

        Parameters:
        ----------
        speed : int or float, optional
            Speed percentage from 0 to 100 (default: 100)

        Examples:
        ---------
        1. `motor.backwards(60)`
        """

        if self._asleep or (self._stby is not None and not self._stby.value()):
            self.wake()
        Log.i(f"Moving {self._name} backwards at speed {speed}")
        self.speed = speed
        self._in1.duty_u16(0)
        self._in2.duty_u16(self.duty_cycle(speed))

    def stop(self):
        """
        Stop the motor by coasting (fast-decay: IN1=0, IN2=0).

        Examples:
        ---------
        1. `motor.stop()`
        """

        Log.i(f"Stopping {self._name} (coast)")
        self.speed = 0
        self._in1.duty_u16(0)
        self._in2.duty_u16(0)

    def brake(self):
        """
        Actively brake the motor (slow-decay: IN1=HIGH, IN2=HIGH).

        Examples:
        ---------
        1. `motor.brake()`
        """

        Log.i(f"Braking {self._name}")
        self.speed = 0
        self._in1.duty_u16(65535)
        self._in2.duty_u16(65535)

    def sleep(self):
        """
        Stop the motor and pull STBY LOW to put the DRV8833 into low-power
        standby mode (if `stby_pin` is configured).

        Examples:
        ---------
        1. `motor.sleep()`
        """

        Log.i(f"Putting {self._name} to sleep")
        self.stop()
        if self._stby is not None:
            self._stby.value(0)
        else:
            Log.w(f"{self._name} has no stby_pin configured; motor stopped only")
        self._asleep = True

    def wake(self):
        """
        Pull STBY HIGH to wake the DRV8833 from standby mode and wait for
        the driver wake-up interval (1 ms).

        Examples:
        ---------
        1. `motor.wake()`
        """

        Log.i(f"Waking {self._name}")
        if self._stby is not None:
            self._stby.value(1)
            sleep(0.001)
        self._asleep = False


"""
A simple test for the motors
This part is not executed when the module is imported,
but can be used for testing.
Uncomment the motor you want to test before running.
"""
if __name__ == "__main__":
    # Test the Motor classes on Pico
    Log.level = INFO
    """
    # 1. Servo test
    servo = Servo(pin=9, name='Test Servo')
    for angle in range(0, 181, 30):
        servo.setAngle(angle)
        sleep(0.5)
    servo.rotate(-90)
    sleep(0.5)
    servo.rotate(180)
    sleep(0.5)
    """
    # 2. DRV8833 Stepper test (AIN1=2, AIN2=3,
    # BIN1=4, BIN2=5, STBY=6)
    stepper = DRV8833Stepper(2, 3, 4, 5, stby_pin=6, name='Test DRV8833 Stepper', mode='full')
    stepper.rotate(90)
    sleep(0.5)
    stepper.setAngle(0)
    sleep(0.5)
    stepper.spin(times=20, direction=-1, speed=0)
    stepper.release()
    stepper.sleep()
    """
    # 3. DRV8833 DC Motor test (Channel A: 2, 3; Channel B: 4, 5; shared STBY=6)
    stby = Pin(6, Pin.OUT)
    dc_a = DRV8833DCMotor(2, 3, stby_pin=stby, name='Test DC A')
    dc_b = DRV8833DCMotor(4, 5, stby_pin=stby, name='Test DC B')
    dc_a.forward(75)
    dc_b.backwards(75)
    sleep(1)
    dc_a.brake()
    dc_b.stop()
    dc_a.sleep()
    """
    Log.i("Testing complete - all motor tests executed")
