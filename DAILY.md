# Chirpleaf Club: the daily run
Goal: one new, genuinely different song a day in four parts = 1 landscape video + 4 Shorts = 5 videos. Quality first: a video that fails a check is not published.

## 1. Check first
- YouTube connection (Zapier) reads channel `UCxrbr5-8-1aGp3d0Q_1URGQ` (Chirpleaf Club). If it does not, stop and tell Marcelin what to reconnect.
- List the channel's titles. Never repeat a topic or lyric already on the channel or in `episodes/`.

## 2. Write the episode: `episodes/<id>.json`
Copy the shape of `alphabet.json` or `happy-dance.json`. Four parts of 48-55 s (each part is one Short). Each part: Intro, Verse 1 (4 lines), Chorus (4 lines), Outro. Original words only: no existing song's lyrics or melody, no brands or known characters.
- Lines of 5-8 easy words and at most 36 letters and spaces (longer ones run off the bottom in landscape), one picture per line, clear rhymes, a chorus that comes back.
- Line kinds
  - picture line: `prop` A-Z (apple butterfly carrot duck egg frog grapes hen ice cream jam kite ladybug moon nest owl pumpkin queen raindrops sun turtle umbrella violin whale fox yoyo zebra), `bg`, `label`, optional `big`
  - dance line: `"scene":"move"`, `move` = clap stomp march flap spin jump bend wiggle sway wave reach freeze robin, optional `card`
  - counting line: `"scene":"count"`, `n` 1-10, `item` = a prop letter
  - chorus lines: `scene` = abc, garden, clap, atoz (alphabet songs only for abc and atoz)
- Worlds (`bg`): barn hill meadow night orchard party patch picnic play pond rain royal savanna sea stage sunny track veg wall woods. Change world with the picture.
- Rotate themes: alphabet, numbers, colours, animals, nursery-style rhymes, dance, everyday routines (washing, tidying, bedtime, sharing).
- Change `style`, `bpm` (96-124) and `key` every episode so songs do not sound alike.
- Metadata: title under 90 characters with the search phrase first, a description that says what the child practises, 10-13 tags, 3 hashtags, short_titles, and the AI-tools line. Call him Chirpleaf, never a robin: on screen he is a yellow chick.

## 3. Make it
`python3 make.py episodes/<id>.json` (resumable; run it again if it stops). It sings, times, animates, films, makes the thumbnail and runs the 11-point check. Takes about 2 hours; start it detached (`setsid nohup ... &`) and wait in the foreground. Never sing and render at the same time: the machine has 7 GB of memory and the run gets killed. If it stops, start the same command again. To stop it on purpose, also run `pkill -f 'engine.py'; pkill -f studio.mjs; pkill chrome`: leftover workers write to the same files as the next run.
If the log says LOOK, a line was sung twice: follow that hint before rendering. Look at 12 frames from each video before uploading: nothing cut off, no leftover lyric or picture, no bars, thumbnail readable.

## 4. Publish (Marcelin approved public posting with the yellow 3D chick on 23 Dec 2026)
Zapier's free and trial plans allow 5 YouTube uploads in any 24 hours, so finished videos wait on a shelf and leave oldest first.
1. `./fit.sh` the landscape file into `out/<id>/up/`, copy the Shorts and thumbnail there, then `python3 shelf.py add <id>`.
2. `python3 shelf.py next` shows how many uploads are allowed now and their fields. If a slot opens within an hour, wait for it. Never try more than it allows: refused tries may count.
3. `./media.sh put <those files>` for public links, then upload ONE AT A TIME with Zapier YouTube "Upload Video": made for kids true, category 27, language en. Landscape: public, with its thumbnail. Shorts: `privacy_status` private plus `publish_at`, random minutes between 08:00 and 21:00 Kigali, at least 70 minutes apart.
4. After each one: `python3 shelf.py done <file> <videoId> <public or time>`. If a call fails, look at the channel's latest uploads before trying again, so nothing is posted twice.
5. When all are confirmed: `./media.sh clear`.
Say "published" only for a video YouTube confirms as public. At the next run, confirm the scheduled ones really went public.

## 5. Report
One short message: what went live (links), what was held back and why, anything Marcelin must do.
