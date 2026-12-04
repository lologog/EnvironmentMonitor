from machine import Pin, I2C, disable_irq, enable_irq
from time import sleep_ms, ticks_ms, ticks_diff
from lcd import LCD
import dht
import _thread

# DHT11 configuration
DHT11_MEAS_PIN = 22
DHT11_MEAS_INTERVAL = 2000 # [ms]

# PIR configuration
PIR_PIN = 16
MOTION_DURATION = 3000 # [ms]

# LCD configuration
I2C_ID = 0
SDA_PIN = 0
SCL_PIN = 1
I2C_FREQ = 100000
LCD_ADDRESS = 0x27

# Shared measurement data
temperature = None
humidity = None
min_temperature = None
max_temperature = None
dht11_error = False
motion_detected = False

# Thread synchronization
lock = _thread.allocate_lock()

# DHT11 API
def init_dht11_sensor():
    return dht.DHT11(Pin(DHT11_MEAS_PIN))

def read_dht11_sensor(sensor):
    sensor.measure()

    temperature = sensor.temperature()
    humidity = sensor.humidity()

    return temperature, humidity

# PIR API
def pir_handler(pin):
    global motion_detected
    motion_detected = True

def init_pir_sensor():
    pir = Pin(PIR_PIN, Pin.IN, Pin.PULL_DOWN)
    pir.irq(trigger=Pin.IRQ_RISING, handler=pir_handler, hard=True)

    return pir

def read_pir_event():
    global motion_detected

    state = disable_irq()

    detected = motion_detected
    motion_detected = False

    enable_irq(state)

    return detected

# LCD API
def init_lcd():
    i2c = I2C(I2C_ID, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=I2C_FREQ)

    devices = i2c.scan()

    if LCD_ADDRESS not in devices:
        raise OSError("LCD not found")

    return LCD(i2c, LCD_ADDRESS)

def display_line(lcd, row, text):
    lcd.move_to(0, row)
    lcd.write((text + " " * 16)[:16])

def display_measurements(lcd, temperature, humidity):
    display_line(lcd, 0, f"Temp: {temperature} C")
    display_line(lcd, 1, f"Wilg: {humidity} %")

def display_error(lcd):
    display_line(lcd, 0, "Blad DHT11")
    display_line(lcd, 1, "")

def display_motion(lcd, motion_count):
    display_line(lcd, 1, f"RUCH! ({motion_count})")

# Pin setup
led = Pin("LED", Pin.OUT)

# Core 1 - Sensor task
def sensor_task():
    global temperature, humidity
    global min_temperature, max_temperature
    global dht11_error

    sensor = init_dht11_sensor()

    while True:
        try:
            temp, hum = read_dht11_sensor(sensor)

        except OSError:
            with lock:
                dht11_error = True

        else:
            with lock:
                temperature = temp
                humidity = hum
                dht11_error = False

                # Update minimum temperature
                if min_temperature is None or temp < min_temperature:
                    min_temperature = temp

                # Update maximum temperature
                if max_temperature is None or temp > max_temperature:
                    max_temperature = temp

        sleep_ms(DHT11_MEAS_INTERVAL)

# Core 0 - Main application
def main():
    lcd = init_lcd()
    pir = init_pir_sensor()

    previous = None

    motion_count = 0
    motion_active = False
    motion_start = 0

    led.off()

    # Start sensor task on core 1
    _thread.start_new_thread(sensor_task, ())

    while True:
        # Read shared measurement data
        with lock:
            temp = temperature
            hum = humidity
            min_temp = min_temperature
            max_temp = max_temperature
            error = dht11_error

        # Handle PIR event
        motion_event = read_pir_event()

        if motion_event:
            motion_count += 1
            motion_active = True
            motion_start = ticks_ms()

            led.on()

            print(f"Motion detected: {motion_count}")

        # Check motion timeout
        if motion_active:
            if ticks_diff(ticks_ms(), motion_start) >= MOTION_DURATION:
                motion_active = False
                led.off()

                previous = None

        lcd_updated = False

        if error:
            if previous != "ERROR":
                display_error(lcd)
                print("DHT11 error")
                previous = "ERROR"

                lcd_updated = True

        elif temp is not None:
            if previous != (temp, hum):
                display_measurements(lcd, temp, hum)

                print(f"Temperature: {temp} C")
                print(f"Humidity: {hum} %")
                print(f"Min temperature: {min_temp} C")
                print(f"Max temperature: {max_temp} C")

                previous = (temp, hum)

                lcd_updated = True

        # Display motion message
        if motion_active:
            if motion_event or lcd_updated:
                display_motion(lcd, motion_count)

        sleep_ms(10)

if __name__ == "__main__":
    main()