# Charli xcx — 360 | Paste this whole file into Sonic Pi and press Run.
# First bars: intro 0, verse 4, lift 12, chorus 20, post 28,
# second verse 32, lift 40, breakdown/chorus 48, outro 56.
use_bpm 120
use_debug false
first_bar = 0
last_bar = 64
voice_level = 0.76
hook_level = 1.0
bass_level = 0.60
drum_level = 0.80

# One character per sixteenth. Lower case is octave 3, capitals octave 4.
# Dot rests, dash holds, repeated letters articulate separate syllables.
pitches = {"g"=>55, "a"=>57, "b"=>59, "C"=>60, "D"=>62,
           "E"=>64, "F"=>65, "G"=>67}
opening = [".... .... .... ...."] * 3 + [".... .... .... FG-D"]
verse_one = [
  "C-C. C-C. CC-C C-b.",
  "C-b. C-Cg ..C. C--.",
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
  "D-Db C-C- CCC- CbC-",
  "b.Fa C-C- CCC- CCC-",
  "b... DED- D-C. g---",
  "D--. ..C. G--- b-D-",
  "DC-- b-C. Cb.b b-C-",
  "bF-. C.C. C..a C.C-",
  "b... DED- D-C. g---",
  "D--. ..C. G--- b-D-"
]
post = ["DC-- .... .... b-C-", ".... .... .... b-C-",
        ".... .... .... b-C.", ".... .... .... G--."]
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

# Stagger the bottom and top of the riff. The fourth bar starts late.
riff = {0=>[52,59], 2=>[60], 4=>[52], 6=>[53], 7=>[60], 9=>[60], 10=>[69]}
turn = {2=>[55,59], 4=>[55], 6=>[57], 7=>[60], 9=>[60], 10=>[72]}

(first_bar..last_bar).each do |bar|
  phrase = bar % 4
  high_bass = [4,20,32].include?(bar - phrase)
  wide = (20..31).include?(bar) || bar >= 48
  syllables = lines[bar].delete(" ")
  pattern = phrase == 3 ? turn : riff
  pattern = turn.merge(0=>[55,67]) if phrase == 3 && bar > 3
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
    lead = nil
    # Rounded pluck with an independent bright attack two octaves up.
    if pattern[step] && step < cutoff_step && bar < 64
      strength = bar < 4 ? 0.68 : 0.47
      strength *= 0.66 if (4..7).include?(bar) || (32..35).include?(bar)
      pattern[step].each do |pitch|
        gain = hook_level * strength * (step == 7 ? 0.84 : 1)
        synth :fm, note: pitch, divisor: 0.5, depth: 0.62, cutoff: 97,
          attack: 0.006, decay: 0.32, sustain_level: 0.36, release: 0.65,
          amp: gain, pan: pitch < 59 ? -0.13 : 0.13
        synth :pulse, note: pitch+12, pulse_width: 0.31, cutoff: 102,
          attack: 0.004, release: 0.36, amp: gain*0.29, pan: -0.17
        synth :beep, note: pitch+24, release: 0.34, amp: gain*0.21, pan: 0.2
      end
    end

    # A short answering figure fills the gaps in the lift.
    if ((12..18).include?(bar) || (40..46).include?(bar)) && step >= 12
      answer = (bar.even? ? {12=>55, 14=>67} : {14=>67})[step]
      if answer
        synth :tri, note: answer, cutoff: 96, attack: 0.01, release: 0.47,
          amp: hook_level*0.21, pan: -0.26
      end
    end

    # The bass transient doubles as the kick. Let it drop out in chorus two.
    if hits[step] && step < cutoff_step
      low, gate = hits[step]
      fade = bar == 52 ? 0.17 : bar == 53 ? 0.55 : 1
      weight = bass_level * fade * (low < 31 ? 1.7 : 1)
      sub = synth :beep, note: low+10, note_slide: 0.065, attack: 0.004,
        sustain: gate*0.25-0.07, release: 0.095, amp: weight*0.89
      synth :tri, note: low, cutoff: 84, sustain: gate*0.25-0.09,
        release: 0.12, amp: weight*0.45
      synth :beep, note: low+19, release: gate*0.29, amp: bass_level*fade*0.24
    end

    if bar >= 4 && bar < 64
      backbeat = step == 4 || (step == 12 && ![19,27,31,47,51,63].include?(bar))
      if backbeat
        snap = drum_level * (step == 4 && phrase >= 2 ? 0.48 : 1)
        sample :perc_snap, rate: 1.19, amp: snap*1.4, pan: 0.08
        sample :elec_hi_snare, rate: 1.12, amp: snap*0.76, pan: -0.07
      end
      if ([25,57].include?(bar) && step == 15) || ([26,27,58].include?(bar) && step == 0)
        sample :drum_cymbal_closed, rate: 1.35, amp: drum_level*0.45
      end
    end

    # Slight scoops into accents and a brighter, wider double on the hook.
    target = pitches[syllables[step]]
    if target && voice_level > 0
      span = 1
      span += 1 while syllables[step+span] == "-"
      accent = span > 1 ? 1.0 : 0.79
      volume = voice_level * accent
      gate = 0.25*span - 0.085
      scoop = span > 1 ? 0.82 : 0.31
      lead = synth :fm, note: target-scoop, note_slide: 0.07,
        divisor: 1, depth: 0.85, cutoff: 102, attack: 0.018,
        sustain: gate, release: 0.095, amp: volume*0.54
      synth :saw, note: target+0.04, cutoff: 101, attack: 0.021,
        sustain: gate, release: 0.085, amp: volume*0.32, pan: -0.12
      # A very short high partial keeps the repeated C syllables distinct.
      synth :pulse, note: target+24, pulse_width: 0.42, cutoff: 111,
        attack: 0.009, release: 0.16, amp: volume*0.15, pan: 0.08
      if wide || target >= 62
        synth :tri, note: target+11.95, cutoff: 100, attack: 0.03,
          sustain: gate, release: 0.13, amp: volume*0.17, pan: 0.32
        synth :beep, note: target+19, attack: 0.025, release: 0.19,
          amp: volume*0.105, pan: -0.38
      end
    end
    # Give both attacks a few milliseconds before starting the pitch slides.
    if sub || lead
      sleep 0.0125
      control sub, note: low if sub
      control lead, note: target if lead
      sleep 0.2375
    else
      sleep 0.25
    end
  end
end
