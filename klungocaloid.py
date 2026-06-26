#!/usr/env python3
"""
klungo sing 4 u...
spoocecow 2026
"""

import os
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

TOY = '/home/mark/Music/midis/cavestory/Cave_Story_-_Balrogs_Theme.mid'
TOY = '/home/mark/Music/midis/Bbtitle2.mid'

ffmpeg_track_tag = 'guh'

def extract_midi(midi_fn:str=TOY) -> funmid.SimplyNotes:
    midi = funmid.MidiFile(midi_fn)
    return midi.to_simplynotes()

#def extract_midi_track(midi:funmid.SimplyNotes, track:int=1) -> tuple[funmid.Notes, int]:
def extract_midi_track(midi:funmid.SimplyNotes, track:int=1) -> FlatNotes:
    # roughly follow what midi2vox.crunch does to get a simple list of notes and rests
    track = midi.by_track()[track]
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

    # do some sanity checkin'
    tick_quantize = midi.ticks_per_beat / 4
    min_note_length = int(4 * (midi.ticks_per_beat / tick_quantize))
    default_bpm = midi.bpm()
    if min_note_length > 32:
        default_bpm = int(midi.bpm() * (min_note_length / 32))
        min_note_length = 32
        print("Notes are too short, increasing bpm to {bpm}".format(bpm=default_bpm))
    if default_bpm > 300:
        tick_quantize = int(tick_quantize * (midi.bpm() / 300))
        default_bpm = 300
        print("BPM too high, increasing tick quantization to {q}".format(q=tick_quantize))
    print(f"tick_quantize: {tick_quantize}")
    min_note_length = int(4 * (midi.ticks_per_beat / tick_quantize))
    return midi2vox.quantize_to_beat(flattened, tick_quantize), tick_quantize

"Ball rog time ball rog time every day is ball rog time"

def main(line:str="doo "*13, final_fn:str='/tmp/fun.mp3', midi_fn:str=TOY, track:int=1):
    midi = extract_midi(midi_fn)
    print(midi)
    notes = extract_midi_track(midi, track)

    #return notes
    d = '/tmp/midifun'
    if True:
    #with tempfile.TemporaryDirectory() as d:

        # chop up line into word wavs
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
        make_final_wav(midi, notes, wavs, start_t, end_t, final_fn)






        stretchfactor = 2



def make_final_wav(midi:funmid.SimplyNotes, notes:FlatNotes, wavs:list[str], start_t:int, end_t:int, final_fn:str):
    bpm = midi.bpm()
    print(f"bpm = {bpm}, ticks_per_beat = {midi.ticks_per_beat}, start_t = {start_t}, end_t = {end_t}")

    ticks_per_s = (midi.ticks_per_beat * bpm) / 60
    tx_per_ms = ticks_per_s / 1000
    total_length_s = end_t / ticks_per_s
    print(f"total length: {total_length_s}s")

    middle_c = 60
    noter = iter(sorted(notes.items()))
    finals = []
    filterstr = ''
    mixstr = ''

    args = ['ffmpeg']
    for wav in wavs:
        args += ['-i', str(wav)]

    #args += ['-filter_complex']
    finallen = len(wavs)

    i = 0
    try:
        for i, wordwav in enumerate(wavs):
        #while True:
            #wordwav = '/home/mark/doo.wav'
            t, note = next(noter)
            while not note.is_on():
                if note.is_rest():
                    print(f"empty space: {note.t}t-{note.dur}t ({note.dur/tx_per_ms}ms of silence")
                t, note = next(noter)

            pitch = note.note

            dur_ticks = note.dur
            dur_ms = dur_ticks / tx_per_ms
            start_ms = (t-start_t)/tx_per_ms
            print(f"This {dur_ticks}t note should be {dur_ms}ms and play at {start_ms}ms")
            pitch_factor = (pitch/middle_c) * (1+(1/8))
            pitch_factor = (pitch/middle_c) * 2**(1/12)
            print(f"pitch in semitones: {pitch-middle_c}, scale factor...{(pitch/middle_c)}? Or boosted slightly: {pitch_factor}")
            # TODO fuck it
            pitch_factor = (pitch/middle_c)
            tempo_factor = midi.ticks_per_beat / dur_ticks
            print(f"Tempo factor: {tempo_factor}?")
            # TODO should we scale the tempo by {length of wav}/dur_ms to prevent overlap?
            # TODO yes the corhagen pasta is a mess
            wav_length_s = float(subprocess.check_output(['soxi', '-D', str(wordwav)]))
            tempo_factor = (wav_length_s*1000)/dur_ms
            print(f"Source wav is {wav_length_s}s, so should adjust by {tempo_factor} to make it {wav_length_s/tempo_factor}s")
            #tempo_factor = 1.0
            filterstr += f"[{i}:a] rubberband=pitch={pitch_factor:.3}:tempo={tempo_factor:.3},adelay={start_ms} [{ffmpeg_track_tag}{i}]; "
            mixstr += f"[{ffmpeg_track_tag}{i}] "
            i += 1
            continue
            dur_s = (dur_ticks / midi.ticks_per_beat)*(60/bpm)
            print(note, str(wordwav), midi.ticks_per_beat)
            print(f"A beat should be {60/bpm}s right? so this note ({dur_ticks} ticks, {dur_ticks/midi.ticks_per_beat} beats) should be {dur_s}s long...?")
            out_fn = str(wordwav).replace('raw', 'good')
            #args = ['rubberband-r3', '--duration', str(dur_s),  '-F', '-p', str(pitch-middle_c), str(wordwav), out_fn]

            semitones_adj = (pitch - middle_c) * 2

            args = ['rubberband-r3', '-F', '--tempo', f'60:{bpm/(stretchfactor)}', '-p', str(semitones_adj), str(wordwav), out_fn]
            print(args)
            subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
            finals.append(out_fn)
    except StopIteration:
        print("ran outta notes")
        finallen = i
        #args = ['ffmpeg']
        #for _ in range(finallen):
        #args += ['-i', '/home/mark/doo.wav']

    # works for shell
    # final_args = args + ['-filter_complex', f'{filterstr} {mixstr} amix=inputs={len(wavs)}', final_fn]

    final_args = args + [f'-filter_complex', f'{filterstr} {mixstr} amix=inputs={finallen}:normalize=0 [out]; [out] dynaudnorm', final_fn]
    print(final_args)
    #if not subprocess.run(args, stdout=subprocess.DEVNULL).returncode == 0:
    #    print("UFHASDUASDHFO"*20)
    print(shlex.join(final_args))
    subprocess.run(shlex.join(final_args), shell=True, stdout=subprocess.DEVNULL)
    print("Done")
    return

    if finals:
        args = ['sox', *finals, final_fn]
        print(args)
        subprocess.run(args)
    print("Done")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        main()