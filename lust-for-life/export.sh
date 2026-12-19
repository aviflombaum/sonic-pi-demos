set -e
cd "$(dirname "$0")"
for spec in "0 248 V3" "120 62 Hook-to-drop" "56 48 Break-to-drop" "30 15 Pocket";do
 set -- $spec
 ffmpeg -y -v error -ss "$1" -t "$2" -i renders/V3.wav -af "afade=t=out:st=$(($2-1)):d=1" -b:a 320k -metadata title="Lust for Life • $3" "renders/$3.mp3"
done
ffmpeg -hide_banner -i renders/V3.mp3 -af 'silencedetect=n=-55dB:d=0.3,ebur128=peak=true:framelog=verbose' -f null - 2>&1|grep -E 'silence_|Duration|Peak:|I:|LRA:'
