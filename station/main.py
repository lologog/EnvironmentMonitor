from machine import Pin, I2C, disable_irq, enable_irq
from time import sleep_ms, ticks_ms, ticks_diff
from lcd import LCD
import dht
import _thread
import gc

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
LCD_VIEW_INTERVAL = 5000 # [ms]

# Memory diagnostics configuration
MEM_REPORT_INTERVAL = 10000 # [ms]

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

# Memory diagnostics
def mem_report():
    gc.collect()
    print(f"Free memory: {gc.mem_free()} bytes")

# Pin setup
led = Pin("LED", Pin.OUT)

# Core 1 - Sensor task
def sensor_task():
    global temperature, humidity
    global min_temperature, max_temperature
    global dht11_error

    sensor = init_dht11_sensor()

    last_measurement = ticks_ms()

    while True:
        if ticks_diff(ticks_ms(), last_measurement) >= DHT11_MEAS_INTERVAL:
            last_measurement = ticks_ms()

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

        sleep_ms(10)

# Core 0 - Main application
def main():
    lcd = init_lcd()
    pir = init_pir_sensor()

    previous = None
    previous_lines = (None, None)

    show_statistics = False
    view_start = ticks_ms()

    last_mem_report = ticks_ms()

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

        # Switch LCD view
        if ticks_diff(ticks_ms(), view_start) >= LCD_VIEW_INTERVAL:
            show_statistics = not show_statistics
            view_start = ticks_ms()

        # Prepare LCD content
        if error:
            line1 = "Blad DHT11"
            line2 = ""

        elif temp is None:
            line1 = ""
            line2 = ""

        elif show_statistics:
            line1 = f"Min: {min_temp} C"
            line2 = f"Max: {max_temp} C"

        else:
            line1 = f"Temp: {temp} C"
            line2 = f"Wilg: {hum} %"

        # Motion message has priority
        if motion_active:
            line2 = f"RUCH! ({motion_count})"

        # Update LCD only when content changes
        if line1 != previous_lines[0]:
            display_line(lcd, 0, line1)

        if line2 != previous_lines[1]:
            display_line(lcd, 1, line2)

        previous_lines = (line1, line2)

        # Measurement diagnostics
        if error:
            if previous != "ERROR":
                print("DHT11 error")
                previous = "ERROR"

        elif temp is not None:
            if previous != (temp, hum):
                print(f"Temperature: {temp} C")
                print(f"Humidity: {hum} %")
                print(f"Min temperature: {min_temp} C")
                print(f"Max temperature: {max_temp} C")

                previous = (temp, hum)

        # Memory diagnostics
        if ticks_diff(ticks_ms(), last_mem_report) >= MEM_REPORT_INTERVAL:
            last_mem_report = ticks_ms()
            mem_report()

        sleep_ms(10)

if __name__ == "__main__":
    main()