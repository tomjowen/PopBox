# IMPORTS
import board
import digitalio
import time
from adafruit_debouncer import Debouncer
import usb_midi
import adafruit_midi
from adafruit_midi.note_on import NoteOn
from adafruit_midi.note_off import NoteOff
import busio, displayio, terminalio
import adafruit_displayio_ssd1306
from adafruit_display_text import label

# Lots of this code could be improved, definitely should move some of this into separate scripts, definitely should be returning things more rather than using global variables.

# Screen Setup

# I2C Setup
displayio.release_displays()
sda, scl = board.GP0, board.GP1
i2c = busio.I2C(scl, sda)
display_bus = displayio.I2CDisplay(i2c, device_address=0x3C)
display = adafruit_displayio_ssd1306.SSD1306(display_bus, width=128, height=64)

# Display context setup
splash = displayio.Group()
display.root_group = splash

# Setup 3 text lines, with initial values
text = "Current Key:"
text_area = label.Label(terminalio.FONT, text=text, color=0xFFFF00, x=28, y=15)
splash.append(text_area)

text = "C Major"
text_area_change = label.Label(terminalio.FONT, text=text, color=0xFFFF00, x=28, y=35)
splash.append(text_area_change)

text = "Variating Up"
text_area_var = label.Label(terminalio.FONT, text=text, color=0xFFFF00, x=28, y=55)
splash.append(text_area_var)

# Pin Setup

# Setup rotary encoder pins
clk_pin = digitalio.DigitalInOut(board.GP14)
clk_pin.direction = digitalio.Direction.INPUT
clk_pin.pull = digitalio.Pull.UP

dt_pin = digitalio.DigitalInOut(board.GP15)
dt_pin.direction = digitalio.Direction.INPUT
dt_pin.pull = digitalio.Pull.UP

sw_pin = digitalio.DigitalInOut(board.GP13)
sw_pin.direction = digitalio.Direction.INPUT
sw_pin.pull = digitalio.Pull.UP
button = Debouncer(sw_pin)

# Setup all 8 keyswitches, with variables for each - var denotes the key for inversions
# I
keyswitch_I = digitalio.DigitalInOut(board.GP16)
keyswitch_I.direction = digitalio.Direction.INPUT
keyswitch_I.pull = digitalio.Pull.UP
key_I = Debouncer(keyswitch_I)

keyswitch_I_var = digitalio.DigitalInOut(board.GP17)
keyswitch_I_var.direction = digitalio.Direction.INPUT
keyswitch_I_var.pull = digitalio.Pull.UP
key_I_var = Debouncer(keyswitch_I_var)

I_chord = []
I_lower = 0
I_upper = 0

# IV

keyswitch_IV = digitalio.DigitalInOut(board.GP18)
keyswitch_IV.direction = digitalio.Direction.INPUT
keyswitch_IV.pull = digitalio.Pull.UP
key_IV = Debouncer(keyswitch_IV)

keyswitch_IV_var = digitalio.DigitalInOut(board.GP19)
keyswitch_IV_var.direction = digitalio.Direction.INPUT
keyswitch_IV_var.pull = digitalio.Pull.UP
key_IV_var = Debouncer(keyswitch_IV_var)

IV_chord = []
IV_lower = 0
IV_upper = 0

#V

keyswitch_V = digitalio.DigitalInOut(board.GP9)
keyswitch_V.direction = digitalio.Direction.INPUT
keyswitch_V.pull = digitalio.Pull.UP
key_V = Debouncer(keyswitch_V)

keyswitch_V_var = digitalio.DigitalInOut(board.GP7)
keyswitch_V_var.direction = digitalio.Direction.INPUT
keyswitch_V_var.pull = digitalio.Pull.UP
key_V_var = Debouncer(keyswitch_V_var)

V_chord = []
V_lower = 0
V_upper = 0

#VI

keyswitch_VI = digitalio.DigitalInOut(board.GP8)
keyswitch_VI.direction = digitalio.Direction.INPUT
keyswitch_VI.pull = digitalio.Pull.UP
key_VI = Debouncer(keyswitch_VI)

keyswitch_VI_var = digitalio.DigitalInOut(board.GP6)
keyswitch_VI_var.direction = digitalio.Direction.INPUT
keyswitch_VI_var.pull = digitalio.Pull.UP
key_VI_var = Debouncer(keyswitch_VI_var)

VI_chord = []
VI_lower = 0
VI_upper = 0

# Setup vars for rotary encoder
last_clk = clk_pin.value
position = 0

# MIDI config
midi = adafruit_midi.MIDI(midi_out=usb_midi.ports[1], out_channel=0)

# Vars for current key + depth
isMajor = False
key = 60
depth = 3

# Dictionary mapping MIDI notes to readable
keyList = {
    60: 'C',
    61: 'C#',
    62: 'D',
    63: 'D#',
    64: 'E',
    65: 'F',
    66: 'F#',
    67: 'G',
    68: 'G#',
    69: 'A',
    70: 'A#',
    71: 'B'
}

# Var for current screen display
isKey = True

toPlay = []

def updateScreen():
    if isKey:
        text_area.text = "Current Key:"
        text_area_change.text = keyReadable()
        text_area_var.text = "Voicing Up"
    else:
        text_area.text = "Depth:"
        text_area_change.text = str(depth)
        text_area_var.text = "Voicing Down"


def keyReadable():
    if isMajor:
        return keyList[key] + " Major"
    else:
        return keyList[key] + " Minor"


def stopPlaying(notes):
    global toPlay

    for note in notes:
        toPlay.remove(note)
        midi.send(NoteOff(note, 0))

    for note in toPlay:
        midi.send(NoteOn(note, 100)) # NEED TO MAKE SO DOESN'T TURN OFF HELD NOTES FROM OTHER CHORDS


def startPlaying(notes):
    global toPlay

    for note in notes:
        toPlay.append(note)

    for note in toPlay:
        midi.send(NoteOn(note, 100))


def get_scale(key, isMajor):
    all_notes = list(range(60, 72))
    major_steps = [2, 2, 1, 2, 2, 2, 1, 2]
    minor_steps = [2, 1, 2, 2, 1, 2, 2, 2]

    if isMajor:
        steps = major_steps
    else:
        steps = minor_steps

    start_index = all_notes.index(key)
    notes = all_notes[start_index:] + all_notes[:start_index]  # Rearranges notes to start with key

    # Build the scale
    scale = [notes[0]]
    idx = 0
    for step in steps:
        idx = (idx + step) % 12
        scale.append(all_notes[(start_index + idx) % 12])

    return scale


def depthChange(isUp):
    global depth  # I see no reason not to just make this global rather than returning it
    global I_upper
    global IV_upper
    global V_upper
    global VI_upper

    if not key_I.value:
        stopPlaying(I_chord[I_lower:I_upper])  # Stops chord if button held, allows live change

    if not key_IV.value:
        stopPlaying(IV_chord[IV_lower:IV_upper])

    if not key_V.value:
        stopPlaying(V_chord[V_lower:V_upper])

    if not key_VI.value:
        stopPlaying(VI_chord[VI_lower:VI_upper])

    if isUp:
        if depth < 15:
            depth += 1
    else:
        if depth > 1:
            depth -= 1

    I_upper = I_lower + depth
    IV_upper = IV_lower + depth
    V_upper = V_lower + depth
    VI_upper = VI_lower + depth

    if not key_I.value:
        startPlaying(I_chord[I_lower:I_upper])  # Restarts chord if button held

    if not key_IV.value:
        startPlaying(IV_chord[IV_lower:IV_upper])

    if not key_V.value:
        startPlaying(V_chord[V_lower:V_upper])

    if not key_VI.value:
        startPlaying(VI_chord[VI_lower:VI_upper])

    updateScreen()


def onI_varpress():
    global I_lower
    global I_upper

    if not key_I.value:
        stopPlaying(I_chord[I_lower:I_upper])

    if isKey:
        I_lower += 1
        I_upper += 1
    else:
        I_lower -= 1
        I_upper -= 1

    if not key_I.value:
        startPlaying(I_chord[I_lower:I_upper])

def onIV_varpress():
    global IV_lower
    global IV_upper

    if not key_IV.value:
        stopPlaying(IV_chord[IV_lower:IV_upper])

    if isKey:
        IV_lower += 1
        IV_upper += 1
    else:
        IV_lower -= 1
        IV_upper -= 1

    if not key_IV.value:
        startPlaying(IV_chord[IV_lower:IV_upper])

def onV_varpress():
    global V_lower
    global V_upper

    if not key_V.value:
        stopPlaying(V_chord[V_lower:V_upper])

    if isKey:
        V_lower += 1
        V_upper += 1
    else:
        V_lower -= 1
        V_upper -= 1

    if not key_V.value:
        startPlaying(V_chord[V_lower:V_upper])

def onVI_varpress():
    global VI_lower
    global VI_upper

    if not key_VI.value:
        stopPlaying(VI_chord[VI_lower:VI_upper])

    if isKey:
        VI_lower += 1
        VI_upper += 1
    else:
        VI_lower -= 1
        VI_upper -= 1

    if not key_VI.value:
        startPlaying(VI_chord[VI_lower:VI_upper])



def get_triad(scale):  # Leaving this as a separate function in case I want to include 7th chords
    return [scale[0], scale[2], scale[4]]


def get_chord(triad):
    chord = []
    for note in triad:
        for i in range((note % 12), 128, 12):
            chord.append(i)
    chord.sort()
    return chord


def onChange(isUp):
    global isMajor
    global key
    global I_chord
    global I_lower
    global I_upper

    global IV_chord
    global IV_lower
    global IV_upper

    global V_chord
    global V_lower
    global V_upper

    global VI_chord
    global VI_lower
    global VI_upper

    if isUp:
        if isMajor:
            isMajor = False
        else:
            if key < 71:
                key += 1
            else:
                key = 60
            isMajor = True
    else:
        if not isMajor:
            isMajor = True
        else:
            if key > 60:
                key -= 1
            else:
                key = 71
            isMajor = False

    # get scale I
    scale_I = get_scale(key, isMajor)

    # get notes in chords of each
    I_triad = get_triad(scale_I)

    if not key_I.value:
        stopPlaying(I_chord[I_lower:I_upper])  # Stops chord if button held, allows live change

    if not key_IV.value:
        stopPlaying(IV_chord[IV_lower:IV_upper])

    if not key_V.value:
        stopPlaying(V_chord[V_lower:V_upper])

    if not key_VI.value:
        stopPlaying(VI_chord[VI_lower:VI_upper])

    I_chord = get_chord(I_triad)
    I_lower = I_chord.index(key)
    I_upper = I_chord.index(key) + depth

    scale_IV = get_scale(scale_I[3],isMajor)
    IV_triad = get_triad(scale_IV)
    IV_chord = get_chord(IV_triad)
    IV_lower = IV_chord.index(scale_I[3])
    IV_upper = IV_chord.index(scale_I[3]) + depth

    scale_V = get_scale(scale_I[4],isMajor)
    V_triad = get_triad(scale_V)
    V_chord = get_chord(V_triad)
    V_lower = V_chord.index(scale_I[4])
    V_upper = V_chord.index(scale_I[4]) + depth

    scale_VI = get_scale(scale_I[5],not isMajor)
    VI_triad = get_triad(scale_VI)
    VI_chord = get_chord(VI_triad)
    VI_lower = VI_chord.index(scale_I[5])
    VI_upper = VI_chord.index(scale_I[5]) + depth

    if not key_I.value:
        startPlaying(I_chord[I_lower:I_upper])  # Restarts chord if button held

    if not key_IV.value:
        startPlaying(IV_chord[IV_lower:IV_upper])

    if not key_V.value:
        startPlaying(V_chord[V_lower:V_upper])

    if not key_VI.value:
        startPlaying(VI_chord[VI_lower:VI_upper])

    text_area_change.text = keyReadable()


onChange(False)

while True:

    current_clk = clk_pin.value
    current_dt = dt_pin.value

    # Detect rotation
    if current_clk != last_clk:
        if current_dt != current_clk:
            position += 1
            if position % 2 == 0:
                if isKey:
                    onChange(False)
                else:
                    depthChange(False)
        else:
            position -= 1
            if position % 2 == 0:
                if isKey:
                    onChange(True)
                else:
                    depthChange(True)

    last_clk = current_clk

    # Check button press
    button.update()
    key_I.update()
    key_I_var.update()
    key_IV.update()
    key_IV_var.update()
    key_V.update()
    key_V_var.update()
    key_VI.update()
    key_VI_var.update()

    if button.fell:
        isKey = not isKey
        updateScreen()

    if key_I_var.fell:
        onI_varpress()

    if key_I.rose:
        stopPlaying(I_chord[I_lower:I_upper])

    if key_I.fell:
        startPlaying(I_chord[I_lower:I_upper])

    if key_IV_var.fell:
        onIV_varpress()

    if key_IV.rose:
        stopPlaying(IV_chord[IV_lower:IV_upper])

    if key_IV.fell:
        startPlaying(IV_chord[IV_lower:IV_upper])

    if key_V_var.fell:
        onV_varpress()

    if key_V.rose:
        stopPlaying(V_chord[V_lower:V_upper])

    if key_V.fell:
        startPlaying(V_chord[V_lower:V_upper])

    if key_VI_var.fell:
        onVI_varpress()

    if key_VI.rose:
        stopPlaying(VI_chord[VI_lower:VI_upper])

    if key_VI.fell:
        startPlaying(VI_chord[VI_lower:VI_upper])

    time.sleep(0.001)
