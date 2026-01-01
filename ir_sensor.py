import RPi.GPIO as GPIO
import time
from multiprocessing import Process, Pipe
from enum import Enum
import socket
import os
import digitalio
import socket

DATA_PIN = None
DATA_OUT = None

START_DURATION = 4532689
SHORT_DURATION = 618885
LONG_DURATION = 1693302
END_DURATION = 39526601
REPEAT_DURATION = 96227218
ERROR = 100000

SOCKET_PATH = "/tmp/ir_socket"

Burst = Enum(
    "Burst",
    [
        ("SHORT", 0),
        ("LONG", 1),
        ("START", 2),
        ("END", 3),
        ("REPEAT", 4),
        ("UNCLASSIFIED", 5),
    ],
)

Signal = Enum(
    "Signal",
    [
        ("POWER", 1),
        ("VOL_PLUS", 2),
        ("FUNC_STOP", 3),
        ("BACK", 4),
        ("PLAY_PAUSE", 5),
        ("FORWARD", 6),
        ("DOWN", 7),
        ("VOL_MINUS", 8),
        ("UP", 9),
        ("ZERO", 10),
        ("EQ", 11),
        ("ST_REPT", 12),
        ("ONE", 13),
        ("TWO", 14),
        ("THREE", 15),
        ("FOUR", 16),
        ("FIVE", 17),
        ("SIX", 18),
        ("SEVEN", 19),
        ("EIGHT", 20),
        ("NINE", 21),
        ("UNKNOWN", 22),
    ],
)

signal_matcher = {
    16753245: Signal.POWER,
    16736925: Signal.VOL_PLUS,
    16769565: Signal.FUNC_STOP,
    16720605: Signal.BACK,
    16712445: Signal.PLAY_PAUSE,
    16761405: Signal.FORWARD,
    16769055: Signal.DOWN,
    16754775: Signal.VOL_MINUS,
    16748655: Signal.UP,
    16738455: Signal.ZERO,
    16750695: Signal.EQ,
    16756815: Signal.ST_REPT,
    16724175: Signal.ONE,
    16718055: Signal.TWO,
    16743045: Signal.THREE,
    16716015: Signal.FOUR,
    16726215: Signal.FIVE,
    16734885: Signal.SIX,
    16728765: Signal.SEVEN,
    16730805: Signal.EIGHT,
    16732845: Signal.NINE,
}


def classify_burst(duration):
    if duration < SHORT_DURATION - ERROR:
        return Burst.UNCLASSIFIED
    elif duration < LONG_DURATION - ERROR:
        return Burst.SHORT
    elif duration < START_DURATION - ERROR:
        return Burst.LONG
    elif duration < END_DURATION - ERROR:
        return Burst.START
    elif duration < REPEAT_DURATION - ERROR:
        return Burst.END
    else:
        return Burst.UNCLASSIFIED


def ns_to_s(ns):
    return ns / 1000000000


def s_to_ns(s):
    return s * 1000000000


def ir_processing(out_pipe):
    try:
        os.unlink(SOCKET_PATH)
    except OSError:
        if os.path.exists(SOCKET_PATH):
            raise

    out_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    out_socket.bind(SOCKET_PATH)
    out_socket.listen(1)
    out_socket_connection, client_address = out_socket.accept()

    try:
        has_started = False
        bit_index = 0
        signal_bytes = 0
        while True:
            data = out_pipe.recv()
            if isinstance(data, int):
                burst = classify_burst(data)
                if has_started:
                    if bit_index == 32:
                        has_started = False
                        try:
                            out_socket_connection.sendall(
                                signal_matcher[signal_bytes].value.to_bytes(4, "big")
                            )
                        except:
                            out_socket_connection.sendall(
                                Signal.UNKNOWN.value.to_bytes(4, "big")
                            )
                    elif burst == Burst.SHORT or burst == Burst.LONG:
                        signal_bytes |= burst.value << (31 - bit_index)
                        bit_index += 1
                elif burst == Burst.START:
                    has_started = True
                    bit_index = 0
                    signal_bytes = 0
    finally:
        out_socket_connection.close()
        os.unlink(SOCKET_PATH)


def ir_recording(in_pipe):
    while bool(DATA_OUT(DATA_PIN)):
        pass

    prev_value = DATA_OUT(DATA_PIN)

    start_time = time.time_ns()
    curr_time = start_time
    value_duration = 0
    prev_time = start_time

    while True:
        curr_time = time.time_ns()
        value_duration += curr_time - prev_time
        prev_time = curr_time

        curr_value = DATA_OUT(DATA_PIN)

        value_changed = bool(abs(curr_value - prev_value))
        if value_changed:
            if bool(prev_value):
                in_pipe.send(value_duration)
            value_duration = 0

        prev_value = curr_value


def ir_controller(data_pin: int):
    global DATA_PIN
    DATA_PIN = data_pin
    global DATA_OUT
    DATA_OUT = GPIO.input

    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(DATA_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

    in_pipe, out_pipe = Pipe()
    processing = Process(
        target=ir_processing, args=(out_pipe,), name="ir_processing", daemon=True
    )
    recording = Process(
        target=ir_recording, args=(in_pipe,), name="ir_recording", daemon=True
    )
    try:
        processing.start()
        recording.start()
        while processing.is_alive() and recording.is_alive():
            pass
    finally:
        print("Killing all subprocesses")
        processing.kill()
        recording.kill()
        GPIO.cleanup()

def digital_input(data_pin):
    return int(digitalio.DigitalInOut(data_pin).value)

class IrSensor:
    def __init__(self, data_pin: int):
        global DATA_PIN
        DATA_PIN = data_pin
        global DATA_OUT
        DATA_OUT = digital_input
        in_pipe, out_pipe = Pipe()
        self.out_pipe = out_pipe
        self.recording = Process(
            target=ir_recording, args=(in_pipe,), name="ir_recording", daemon=True
        )
        self.recording.start()

    def get_signal(self):
        has_started = False
        bit_index = 0
        signal_bytes = 0
        while True:
            data = self.out_pipe.recv()
            if isinstance(data, int):
                burst = classify_burst(data)
                if has_started:
                    if bit_index == 32:
                        has_started = False
                        try:
                            return signal_matcher[signal_bytes]
                        except:
                            return Signal.UNKNOWN
                    elif burst == Burst.SHORT or burst == Burst.LONG:
                        signal_bytes |= burst.value << (31 - bit_index)
                        bit_index += 1
                elif burst == Burst.START:
                    has_started = True
                    bit_index = 0
                    signal_bytes = 0

    def __iter__(self):
        return self
    
    def __next__(self):
        if self.recording.is_alive():
            return self.get_signal()
        else:
            raise StopIteration