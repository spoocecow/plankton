#!/usr/env python3
"""
klungo sing 4 u...
spoocecow 2026
"""
import itertools
import os
import random
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

import funmid
import midi2vox

# map a time to a single note
FlatNotes = dict[int, funmid.MidiNote]

tts = ['espeak', '-s', '60']
pitcher = 'rubberband-r3'

MIDIDIR = '/home/mark/Music/midis/music'

#TOY = '/home/mark/Music/midis/Bbtitle2.mid'
TOY = '/home/mark/Desktop/Stupid Crap/midis/music/console/sega/genesis/starlite.mid'
TACK = 1

DOOT_MODE = False
DOOT = '/home/mark/doo.wav'
MAX_DOOTS = 50

ffmpeg_track_tag = 'guh'

def extract_midi(midi_fn:str=TOY) -> funmid.SimplyNotes:
    midi = funmid.MidiFile(midi_fn)
    return midi.to_simplynotes()

def extract_midi_track(midi:funmid.SimplyNotes) -> FlatNotes:
    # roughly follow what midi2vox.crunch does to get a simple list of notes and rests
    trax = midi.by_track()
    # get whatever the first track is
    track = trax.get(sorted(trax.keys())[0])
    final_notes = [n for n in track if n.what == funmid.MidiNote.NOTE_ON]
    better = midi.copy(notes=final_notes)
    flattened = {}
    for t, notes in sorted(better.by_time().items()):
        if len(notes) > 1:
            note = midi2vox.get_chord_root(notes)
        else:
            note = notes[0]
        flattened[t] = note
    return flattened


def make_audio(line:str="doo "*13, midi_fn:str=TOY, final_path:str='/tmp/midifun/duhhhhhh.opus'):
    midi = extract_midi(midi_fn)
    print(midi)
    notes = extract_midi_track(midi)

    # chop up line into word wavs
    with tempfile.TemporaryDirectory() as d:
        wavs = []
        for i, word in enumerate(line.split()):
            fn = Path(d) / f'raw_{i:03}.wav'
            if subprocess.run(['espeak', '-z', '-w', fn, word]).returncode == 0:
                wavs.append(fn)

        # figure out total length
        start_t = -1
        end_t = 0
        print("\n" + '@' * 40)
        L = len(line.split())
        for t, note in sorted(notes.items()):
            if not note.is_on():
                continue
            if start_t < 0:
                start_t = t
            print(note)
            end_t = note.t + note.dur
            L -= 1
            if not L:
                break
        print("\n" + '@' * 40)

        # now, map each word to each note's pitch and length
        make_final_wav(midi, notes, wavs, start_t, end_t, final_path)


def make_final_wav(midi:funmid.SimplyNotes, notes:FlatNotes, wavs:list[str], start_t:int, end_t:int, final_fn:str):
    bpm = midi.bpm()
    if bpm > 180:
        bpm = 180
    print(f"bpm = {bpm}, ticks_per_beat = {midi.ticks_per_beat}, start_t = {start_t}, end_t = {end_t}")

    ticks_per_s = (midi.ticks_per_beat * bpm) / 60
    tx_per_ms = ticks_per_s / 1000
    total_length_s = end_t / ticks_per_s
    print(f"total length: {total_length_s}s")

    middle_c = 60
    noter = list(sorted(notes.items()))
    finals = []
    filterstr = ''
    mixstr = ''

    args = ['ffmpeg']
    if DOOT_MODE:
        args += ['-i', DOOT]
    else:
        for wav in wavs:
            args += ['-i', str(wav)]


    if DOOT_MODE:
        wavsrc = [DOOT] * MAX_DOOTS
    else:
        wavsrc = wavs
    finallen = len(wavsrc)

    i = ni = 0
    try:
        for i, wordwav in enumerate(wavsrc):
            t, note = noter[ni]
            ni += 1
            while not note.is_on():
                if note.is_rest():
                    print(f"empty space: {note.t}t-{note.dur}t ({note.dur/tx_per_ms}ms of silence")
                t, note = noter[ni]
                ni += 1

            pitch = note.note

            dur_ticks = note.dur
            dur_ms = dur_ticks / tx_per_ms
            start_ms = (t-start_t)/tx_per_ms
            print(f"This {dur_ticks}t note should be {dur_ms}ms and play at {start_ms}ms")
            pitch_factor = (pitch/middle_c)
            # slight boost to make it sound a little better
            pitch_factor *= 2**(1/12)
            print(f"pitch in semitones: {pitch-middle_c}, scale factor...{(pitch/middle_c)}? Or boosted slightly: {pitch_factor}")
            tempo_factor = midi.ticks_per_beat / dur_ticks
            print(f"Tempo factor: {tempo_factor}?")

            # attempt to scale wavs to prevent overlap / represent held notes
            wav_length_s = float(subprocess.check_output(['soxi', '-D', str(wordwav)]))
            #tempo_factor = 1.0
            tempo_factor = (wav_length_s*1000)/dur_ms
            # TODO: if a note is artificially short (brief dur with nothing after), we should NOT cut it off
            # TODO: i.e. use knowledge of next word to clamp how much we...clamp
            if tempo_factor > 2 and ni < len(noter)-1:
                # are we squishing too much unnecessarily?
                nextt, nextnote = noter[ni+1]
                gap_ms = (nextt - t) / tx_per_ms
                if gap_ms >= dur_ms:
                    print(f"Extending this note from a factor of {tempo_factor} to {(wav_length_s*1000)/gap_ms}")
                    tempo_factor = (wav_length_s*1000/gap_ms)

            if tempo_factor > 4:
                tempo_factor = 4.0
            print(f"Source wav is {wav_length_s}s, so should adjust by {tempo_factor} to make it {wav_length_s/tempo_factor}s")
            in_idx = 0 if DOOT_MODE else i
            filterstr += f"[{in_idx}:a] rubberband=pitch={pitch_factor:.3}:tempo={tempo_factor:.3},adelay={start_ms} [{ffmpeg_track_tag}{i}]; "
            mixstr += f"[{ffmpeg_track_tag}{i}] "
            i += 1

    except IndexError:
        print("ran outta notes")
        finallen = i

    final_args = args + [f'-filter_complex', f'{filterstr} {mixstr} amix=inputs={finallen}:normalize=0 [out]; [out] dynaudnorm', '-y', final_fn]
    print(final_args)

    print(shlex.join(final_args))
    subprocess.run(shlex.join(final_args), shell=True, stdout=subprocess.DEVNULL)
    print("Done")


def klungocaloid(line:str, tempf:str):
    print(f"original line: {line!r}")
    midi_fn = ''
    if not line.split():
        syllable = random.choice(['doo', 'ba', 'dee', 'la'])
        line = ' '.join([syllable] * random.randint(15,70))
    last_token = line.split()[-1]
    if 'https://www.vgmusic.com/music' in last_token or 'https://vgmusic.com/music' in last_token:
        midi_url = last_token
        midi_fn = midi_url.replace("https://www.vgmusic.com/music", MIDIDIR)
        midi_fn = midi_fn.replace("https://vgmusic.com/music", MIDIDIR)
        print(f"{midi_fn} exists? {os.path.exists(midi_fn)}")
        if not os.path.exists(midi_fn):
            midi_fn = ''
        else:
            line = ' '.join(line.split()[:-1])
    if not midi_fn:
        midis = []
        for mdir in (
                MIDIDIR + "/console/sega/genesis",
                MIDIDIR + "/console/nintendo/nes",
                MIDIDIR + "/console/nintendo/n64",
                MIDIDIR + "/console/nintendo/snes",
        ):
            midis.extend( [Path(mdir) / Path(fn) for fn in os.listdir(mdir)] )
        midi_fn = random.choice(midis)

    if len(line.split()) == 1:
        syllable = line.strip()
        line = ' '.join([syllable] * random.randint(15,70))
    elif len(line.split()) == 0:
        syllable = random.choice(['doo', 'ba', 'dee', 'la'])
        line = ' '.join([syllable] * random.randint(15,70))
    print(f"final: line={line!r} midi_fn:{midi_fn}")
    make_audio(line, midi_fn, tempf)
    midi_base_fn = os.path.relpath(midi_fn, MIDIDIR)
    sayings = (
        f"I sang along to {midi_base_fn}",
        f"me sing 2 {midi_base_fn}",
        f"me use {midi_base_fn} ok",
        f"duhh this to tune of {midi_base_fn}",
    )
    return random.choice(sayings)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        make_audio(sys.argv[1])
    else:
        import random
        p = '/home/mark/Music/midis/music/console/sega/genesis'
        fn = random.choice(os.listdir(p))
        print(fn)
        make_audio(midi_fn=str(Path(p) / Path(fn)))