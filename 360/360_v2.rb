# Charli xcx — 360 v2 | Paste this whole file into Sonic Pi and press Run.
# First bars: intro 0, verse 4, lift 12, chorus 20, post 28,
# second verse 32, lift 40, breakdown/chorus 48, outro 56.
use_bpm 120
use_debug false
first_bar = 0
last_bar = 64
voice_level = 0.85
hook_level = 0.53
bass_level = 1.03
drum_level = 0.74

# One character per sixteenth. Lower case is octave 3, capitals octave 4.
# Dot rests, dash holds, repeated letters articulate separate syllables.
pitches = {"g"=>55, "a"=>57, "b"=>59, "C"=>60, "D"=>62,
           "E"=>64, "F"=>65, "G"=>67}
opening = [".... .... .... ...."] * 3 + [".... .... .... FG-D"]
verse_one = [
  "C--. C-C. CC-C C-b.",
  "C--. C-Cg C.C. C--.",
  "C-C. C-CC gCb. CC--",
  "g--. ggCD C-C. ggCD",
  "C-C. C-Cb C.CC C-C.",
  "..C- C... C.CC C--.",
  "..C. C-C. C.CC C-g.",
  "C-C. CbCC C-.. ggCD"
]
lift = [
  "C--. .DD- C-D- --E-",
  ".... .... C-aC C.bg",
  ".... .DD. C-D- --E-",
  "ED.. .bC- C-Ca EFDE",
  "DC-- .DE. C-D- --ag",
  ".... .bD- D-D- -EDE",
  "E... .DD. C-D- --bg",
  ".... C--. ..bb g.D."
]
chorus = [
  "D-Db C--. CCC- CbC-",
  "b-ba C-CC CC-C CCC-",
  "b... DED- D-C. g---",
  "D--. ..C. G--- b-D-",
  "DC-- b-C. C.b. bbC-",
  "b--. C..C C..a C.C-",
  "b... DED- D-C. g---",
  "D--. ..C. G--- b-D-"
]
post = ["DC-- .... .... bCC-", ".... .... .... bCC-",
        ".... .... .... bCC.", ".... .... .... G--."]
verse_two = [
  "C-C. C-C. ..C. CC--",
  "C-C. C-CC C.CC C-C.",
  ".bC. C-C. C-C. CC--",
  "C.C. C--C CC-C C.CG",
  "C-C. C-C. C-C. C-Cb",
  "CaCC C-C- C-CC C--.",
  "b.CC C-C. b.C. bCC.",
  "a-g. .g.. g.g. gagg"
]
outro = post[0,3] + [".... ..C. G--- b-D-"]
second_lift = lift.dup
second_lift[0] = ".... .DD- C-D- --E-"
second_lift[3] = ".Dgg .bC. ggCb EFDE"
second_lift[6] = "FE.E ..DE C-D- --Cg"
lines = opening + verse_one + lift + chorus + post + verse_two +
  second_lift + chorus + outro + outro + ["DC-- ---. .... ...."]

# The riff brightens at the attack, then the filter closes over the tail.
riff = {0=>[52,59], 2=>[60], 4=>[52], 6=>[53], 7=>[60], 9=>[60], 10=>[69]}
turn = {2=>[55,59], 4=>[55], 6=>[57], 7=>[60], 9=>[60], 10=>[72]}
breaks = {19=>8,37=>5,47=>8}
bars = first_bar..last_bar
in_thread do
  with_fx :reverb, room: 0.38, damp: 0.56, mix: 0.13 do
    with_fx :echo, phase: 0.375, decay: 1.22, mix: 0.10 do
      bars.each do |bar|
        phrase = bar % 4
        pattern = phrase == 3 ? turn : riff
        answer = (12..18).include?(bar) || (40..46).include?(bar) ||
          (28..30).include?(bar) || (56..62).include?(bar)
        16.times do |step|
          plucks = []
          if bar < 64 && step < (breaks[bar] || 16)
            notes = pattern[step] || []
            notes = [67] if answer && step == 14
            notes = [55,67] if phrase == 3 && bar > 7 && step == 0
            notes.each do |pitch|
              gain = hook_level * (bar < 4 ? 0.76 : 0.51)
              gain *= 0.68 if [4,20,32].include?(bar-phrase)
              gain *= 0.65 if step == 14
              tail = step == 7 ? 0.42 : 0.64
              plucks << (synth :pulse, note: pitch+0.29, note_slide: 0.075,
                pulse_width: 0.19, cutoff: 110, cutoff_slide: 0.22,
                attack: 0.003, decay: 0.30, sustain_level: 0.53,
                release: tail, amp: gain*0.73, pan: -0.18)
              synth :tri, note: pitch+0.025, attack: 0.006, decay: 0.28,
                sustain_level: 0.42, release: tail, amp: gain*0.61, pan: 0.17
              synth :beep, note: pitch+23.93, release: 0.23, amp: gain*0.27
            end
          end
          sleep 0.015
          plucks.each_with_index do |node, i|
            control node, note: notes[i], cutoff: notes[i]+13
          end
          sleep 0.235
        end
      end
    end
  end
end

# Tune the sub and its overtones together so they don't cancel on low E.
in_thread do
  bars.each do |bar|
    phrase = bar % 4
    high_bass = [4,20,32].include?(bar - phrase)
    root = phrase == 3 ? 31 : 28
    octave = high_bass ? 12 : 0
    # Each bass hit carries its own gate length. Short gaps are intentional.
    hits = {0=>[root+octave,2.4], 6=>[root+octave+1,3.4], 10=>[29,2.4]}
    if phrase == 2
      hits.delete(0)
      hits[2] = [root+octave,3.9]
    elsif phrase == 3
      hits = {0=>[31+octave,2.4], 4=>[31+octave,2.8],
              7=>[33+octave,2.4], 10=>[33,2.4], 13=>[33,3]}
    end
    hits[13] = [29,3] if [29,57,61].include?(bar)
    hits.delete(13) if bar == 31
    hits = {} if bar < 4 || (48..51).include?(bar) || [27,55,63,64].include?(bar)
    cutoff_step = {19=>8,37=>3,47=>8}[bar] || 16

    16.times do |step|
      sub = nil
      thump = nil
      if hits[step] && step < cutoff_step
        low, length = hits[step]
        weight = bass_level * (bar == 52 ? 0.17 : bar == 53 ? 0.55 : 1)
        thump = synth :beep, note: low+29, note_slide: 0.055,
          attack: 0.002, release: 0.145, amp: weight*0.75
        sub = synth :square, note: low+3.8, note_slide: 0.094,
          cutoff: 96, cutoff_slide: 0.28, attack: 0.003,
          sustain: length*0.25-0.09, release: 0.13, amp: weight*0.84
        synth :beep, note: low+12, release: 0.14, amp: weight*0.39
        synth :beep, note: low+31.02, release: 0.34, amp: weight*0.13
      end
      if bar >= 4 && bar < 64
        backbeat = step == 4 || (step == 12 && ![19,27,31,47,51,63].include?(bar))
        if backbeat
          light = step == 4 && phrase >= 2
          snap = drum_level * (light ? 0.43 : 1)
          sample :perc_snap, rate: 1.32, amp: snap*0.56, pan: 0.16
          sample :elec_hi_snare, rate: 1.22, amp: snap*0.45, pan: -0.11
          synth :noise, cutoff: 86, res: 0.73, attack: 0.002, sustain: 0.058,
            release: 0.31, amp: snap*0.96
          synth :noise, cutoff: 111, res: 0.36, attack: 0.033,
            release: 0.21, amp: snap*0.58, pan: -0.21
        end
        if ([25,57].include?(bar) && step == 15) || ([26,27,58].include?(bar) && step == 0)
          sample :drum_cymbal_closed, rate: 1.35, amp: drum_level*0.45
        end
      end
      sleep 0.0125
      control thump, note: low+1 if thump
      control sub, note: low, cutoff: low+26 if sub
      sleep 0.2375
    end
  end
end

# Voice: each vowel has a different balance of harmonics above the melody.
# One vowel per onset, upper case for emphasis. Chosen by spectral balance.
vowels = [
  "", "", "", "OOU",
  "uUaaaUUO", "uOoiauO", "AuauuaooAU", "iaeaaaaeoaa",
  "uoAiuUUUuu", "OuooOO", "aAeaouOI", "aouuoUaooAa",
  "aIaaAO", "UiAaAE", "iaAAO", "oauioauAAaa",
  "aaiaAAOA", "EuoiAAA", "EooAUAA", "aAoAU",
  "uueuauuaUU", "ouuUuuaouoUe", "oaOoaaO", "aaaAA",
  "aaUuEaaUE", "ooiooua", "OeooaaO", "aAAeA",
  "aauia", "uia", "uia", "A",
  "OuOooAu", "UauouauUaA", "uoaaauAU", "iaUaauaaau",
  "aoUoUoOOu", "iiEUUoUUUU", "ouOaoooOOO", "eueiaOiou",
  "IaAEO", "uiAAAU", "iaAAO", "aiiuioOauaAAa",
  "aaiaAAAE", "OuuiAAA", "UaaooAUOA", "aAUAU",
  "UuoUuuuaUU", "ouuUUUIoooUA", "UeAOAAO", "AEOAA",
  "AAUuAauUA", "ooiOoAA", "IeaeaaO", "AaOEA",
  "aauia", "uia", "uia", "aaeA",
  "aauia", "uia", "uiA", "AAEA",
  "AA",
]
# Relative amplitudes of the fundamental and the main vocal resonances.
tones = {
  "a"=>[0.59,0.36,0.36,0.22,0.09,0.15],
  "o"=>[0.71,0.42,0.18,0.12,0.08,0.10],
  "u"=>[0.87,0.21,0.10,0.08,0.05,0.09],
  "e"=>[0.64,0.27,0.17,0.36,0.24,0.16],
  "i"=>[0.78,0.12,0.08,0.05,0.15,0.32]
}
partials = [0,12,19.02,24,27.86,38.04]

# Short bursts of air on the sibilants, independent of the pitched part.
air = {5=>[11],6=>[10,11],8=>[2,9],9=>[14],10=>[3],11=>[2],
       12=>[5,14],13=>[13],14=>[5,13],15=>[0,9],16=>[5],17=>[11,13,15],
       19=>[10,12,13],20=>[9,13,15],21=>[11],22=>[11],25=>[3,5,7,10,13,15],
       26=>[0,11],32=>[3,7],33=>[3,13],34=>[10],35=>[1],36=>[3,7],
       37=>[3,9],38=>[7,14]}
in_thread do
  with_fx :hpf, cutoff: 109 do
    bars.each do |bar|
      marks = air[(40..55).include?(bar) ? bar-28 : bar] || []
      16.times do |step|
        if marks.include?(step)
          synth :noise, cutoff: 129, res: 0.2, attack: 0.025, release: 0.137,
            amp: voice_level*0.45, pan: step.even? ? 0.09 : -0.09
        end
        sleep 0.25
      end
    end
  end
end

with_fx :reverb, room: 0.29, damp: 0.46, mix: 0.12 do
  bars.each do |bar|
    syllables = lines[bar].delete(" ")
    wide = (20..31).include?(bar) || bar >= 48
    index = 0
    16.times do |step|
      target = pitches[syllables[step]]
      if target && voice_level > 0
        span = 1
        span += 1 while syllables[step+span] == "-"
        vowel = vowels[bar][index] || "u"
        shape = tones[vowel.downcase]
        volume = voice_level * (vowel == vowel.upcase ? 0.45 : 0.32)
        gate = span*0.25 - (span == 1 ? 0.102 : 0.106)
        # The three-note post-chorus pickup dips between B and B-flat.
        pickup = ((28..30).include?(bar) || [56,57,58,60,61,62].include?(bar)) && step >= 12
        target -= 0.86 if pickup && step == 12
        volume *= 0.68 if pickup && step == 13
        bend = (index.even? ? -0.49 : 0.22) * (span > 1 ? 1.7 : 1)
        nodes = []
        partials.each_with_index do |offset, k|
          nodes << (synth :beep, note: target+offset+bend, note_slide: 0.058,
            attack: k < 2 ? 0.022 : 0.011, sustain: gate,
            release: 0.089, amp: volume*shape[k], pan: k.even? ? 0.04 : -0.04)
        end
        if wide || target >= 62
          synth :beep, note: target+11.96, attack: 0.034,
            sustain: gate, release: 0.116, amp: volume*0.15, pan: 0.15
          synth :tri, note: target+0.09, attack: 0.055, cutoff: 105,
            sustain: gate, release: 0.12, amp: volume*0.24, pan: 0.58
          synth :saw, note: target-0.09, attack: 0.042, cutoff: 112,
            sustain: gate, release: 0.083, amp: volume*0.32, pan: -0.58
        end
        sleep 0.011
        nodes.each_with_index do |node, k|
          control node, note: target+partials[k]
        end
        index += 1
        sleep 0.239
      else
        sleep 0.25
      end
    end
  end
end
