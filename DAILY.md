# Chirpleaf Club: the daily run
Goal: one new, genuinely different song a day in four parts = 1 landscape video + 4 Shorts = 5 videos. Quality first: a video that fails a check is not published.

## 1. Check first
- YouTube connection (Zapier) reads channel `UCxrbr5-8-1aGp3d0Q_1URGQ` (Chirpleaf Club). If it does not, stop and tell Marcelin what to reconnect.
- List the channel's titles. Never repeat a topic or lyric already on the channel or in `episodes/`.

## 2. Write the episode: `episodes/<id>.json`
Copy the shape of `alphabet.json` or `robin-dance.json`. Four parts of 48-55 s (each part is one Short). Each part: Intro, Verse 1 (4 lines), Chorus (4 lines), Outro. Original words only: no existing song's lyrics or melody, no brands or known characters.
- Lines of 5-8 easy words, one picture per line, clear rhymes, a chorus that comes back.
- Line kinds
  - picture line: `prop` A-Z (apple butterfly carrot duck egg frog grapes hen ice cream jam kite ladybug moon nest owl pumpkin queen raindrops sun turtle umbrella violin whale fox yoyo zebra), `bg`, `label`, optional `big`
  - dance line: `"scene":"move"`, `move` = clap stomp march flap spin jump bend wiggle sway wave reach freeze robin, optional `card`
  - counting line: `"scene":"count"`, `n` 1-10, `item` = a prop letter
  - chorus lines: `scene` = abc, garden, clap, atoz (alphabet songs only for abc and atoz)
- Worlds (`bg`): barn hill meadow night orchard party patch picnic play pond rain royal savanna sea stage sunny track veg wall woods. Change world with the picture.
- Rotate themes: alphabet, numbers, colours, animals, nursery-style rhymes, dance, everyday routines (washing, tidying, bedtime, sharing).
- Change `style`, `bpm` (96-124) and `key` every episode so songs do not sound alike.
- Metadata: title under 90 characters with the search phrase first, a description that says what the child practises, 10-13 tags, 3 hashtags, short_titles, the AI-tools line, and always the character credit:
  Character model based on "Mango Bird" by Miaru3d (sketchfab.com/miaru3d), CC BY 4.0, modified.

## 3. Make it
`python3 make.py episodes/<id>.json` (resumable; run it again if it stops). It sings, times, animates, films, makes the thumbnail and runs the 11-point check.
Look at 12 frames from each video before uploading: nothing cut off, no leftover lyric or picture, no bars, thumbnail readable.

## 4. Publish
Files with `passed: true` only. Run `./fit.sh` on the landscape file (GitHub takes files under 100 MB), then `./media.sh put` to get the public link, upload with Zapier YouTube "Upload Video" using the fields in `out/<id>/upload.json`, made for kids true. Spread the day's videos over random times. Confirm each upload from the returned video id and status. Remove the file from the `media` branch afterwards.
Say "published" only for a video YouTube confirms as public.

## 5. Report
One short message: what went live (links), what was held back and why, anything Marcelin must do.
