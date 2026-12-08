---
name: elevenchimetts-tts
description: Everything on elevenchimetts.com (ElevenChime) over its API - voiceovers (ElevenLabs, "ElevenLabs v4", MiniMax, Microsoft, Speechify, NoteGPT, Voice AI; 1 credit per character on paid providers), voice library search, re-downloads, plus Music Studio (music tracks, sound effects) and Image Studio (images), which cost 0 credits. Use when a voice, music, sound effect or image is made on elevenchimetts.com / ElevenChime.
---

# elevenchimetts.com (ElevenChime): voice, music, sound effects, images

Key: env `ELEVENCHIMETTS_API_KEY`, else a `.env` file in this skill's folder (`ELEVENCHIMETTS_API_KEY=...`), else `~/.env`. Header `x-api-key`. Base `https://elevenchimetts.com`. Never write the key into logs, replies or shared files. The docs page (`/documentation`, login needed) prints the real key in its example: never copy page text into files. Python 3 standard library only. Setting it up for another person or agent: [`references/SETUP.md`](./references/SETUP.md).

Both scripts are in [`scripts/`](./scripts/) (written `<skill>/scripts/` below).

## Voice: `python3 <skill>/scripts/elevenchimetts_tts.py <cmd>`
- `library --provider elevenlabs|elevenlabs_v4|minimax|microsoft|voiceai|speechify|notegpt --q ... --lang ... --gender male --per 20 [--previews]` (0 credits). `--lang`: `English` for elevenlabs/minimax, `en-us` for elevenlabs_v4/microsoft, `en` for speechify.
- `voices` — own clones (use with `--provider elevenlabs`)
- `tts <text_file> <out.wav> <voice_id> --provider elevenlabs --model eleven_v3 --speed 1.0 [--stability --similarity --style]` — async with polling above 1,500 chars. Writes `out.wav` and `out-task.json` (log_id, cost, remaining_credits).
- `job <log_id> [--download out.wav]` — status, or re-download, 0 credits
- `history [--download <id> out.wav]` — recent jobs, 0 credits

## Music, sound effects, images: `python3 <skill>/scripts/chime_studio.py <cmd>` (0 credits)

- `music <out_dir> <name> "<prompt>" [--style ".."] [--instruments ".."] [--vocals]` -> `<name>-1.mp3`, `<name>-2.mp3`, `<name>-job.json`. 2 tracks a request, about 3-3.5 min each, back in about 1 min. 20 requests a day (the start reply's `music_remaining`). Without `--vocals` the prompt gets "Instrumental, no vocals, no lyrics."
- `sfx <out_dir> <name> "<prompt>" <seconds>` -> `<name>.mp3`, `<name>-job.json`. 2-10 s whole (the server refuses 1 s), prompt max 200 chars, 16 kHz mono mp3. Not counted in the 20 music requests. The backend sometimes says `ProxyError`: tried 3 times, 20 s apart, then STOP.
- `image "<prompt>" <out.png> [--style nano-banana-2] [--ratio 16:9] [--ref a.png ...] [--upscale]` -> `out.png`, `out-job.json`. Styles: nano-banana, nano-banana-2, nano-banana-2-1, nano-banana-2-lite, seedream-4-5, mai-image-2-6. Up to 4 reference images, only on nano-banana, nano-banana-2-1, nano-banana-2-lite. Pro plan: 250 images a day (`image_remaining`).

## Endpoints

- `POST /api/tts` JSON {provider, text, voice_id, model_id, speed, stability, similarity_boost, style, speaker_boost, emotion (minimax), pitch (microsoft), async}. Reply `{log_id, audio_url, cost, remaining_credits}`; with `async` only `log_id`: poll `POST /api/check-tts-job {"log_id"}` until `status` `ready` (`url`) or `failed` (`msg`). Works for any past log_id.
- `GET /api/history` (not in docs) last jobs with file `url`. No balance endpoint: credits come only in the tts reply and on the dashboard.
- Libraries: `/api/elevenlabs-library`, `/api/elevenlabs-v4-library`, `/api/minimax-library`, `/api/microsoft-library`, `/api/voice-ai-library` (page, size, search/search_query, gender, language); `/api/library-voices?provider=speechify|notegpt`.
- Music and sound effects: `POST /api/music-studio/generate` {tool_type `music` (prompt, style, instruments) or `sound_effect` (prompt, duration "2".."10")} -> `log_id`; poll `POST /api/music-studio/check-status` {log_id, tool_type} until `ready`: music gives `tracks[].audioUrl/title/duration`, a sound effect gives `audio_url`. tool_type `sfx` is accepted but never gives a file.
- Images: `POST /api/generate-deepai` {prompt, style_id, aspect_ratio, upscale_4x, reference_images: [data URIs]} -> `log_id`; poll `POST /api/check-image-job` {log_id} until `ready` (`urls`, `image_remaining`).
- Not in the scripts: `POST /api/tts-multi` (2–20 lines in one file, `pause_ms`, then check-tts-job); clone `POST /api/voice-clone` (multipart label, file 12 s–2 min, remove_noise) → `POST /api/check-job-status` → `GET /api/voices`; `DELETE /api/voice/<id>`.

## Known (voice tested 29 Nov 2026; music, sfx, image 7 Dec 2026)

- Pro plan: 8M credits/month (5,500 PKR), 40k chars a request, 3 jobs at once. API only from Starter up (not Lite).
- Paid, 1 credit/char: `elevenlabs`, `elevenlabs_v4`, `minimax`. Free (0 credits, "free mode", can change): `speechify`, `notegpt`, `voiceai` (max 1,000 chars), `microsoft`.
- `elevenlabs` has only 48 library voices (32 English, 9 French, 3 German, 3 Spanish, 1 Arabic; no child, no Portuguese) plus own clones. Not the full ElevenLabs shared library: ai33 voice ids are not there.
- Audio tags with `elevenlabs` + `eleven_v3`: `[whispers]` was spoken as the word "Whispers", not acted.
- `elevenlabs_v4`: 215 voices (156 en-us), model `eleven_v4`, no `model_id` needed. One v4 job in history failed with a server 500.
- v4 tags (tag test 29 Nov, voice Marco, 26 takes): only square brackets work, and no tag was spoken as a word.
  - Sounds, all acted: `[pause]` (+0.5 s silence), `[long-pause]` (+1.2 s), `[laugh]` `[laughs]` `[chuckle]` (short laugh bursts), `[sigh]` `[sighs]` (owner heard it), `[breath]` (quiet inhale), `[tongue-click]`, `[hum-tune]` (1.4 s of humming), `[gasps]`, `[whispers]` (real whisper: 6.7 dB quieter, 14% voiced vs 55%).
  - Emotions: clear change with `[excited]` `[angry]` `[shouts]` `[scared]` (pitch up to an octave, louder), `[sad]` (lower, breathy, slower), `[crying]` (sobs before the line), `[nervous]` (breath first, rushed). `[sarcastic]` `[curious]` `[mischievously]` barely change the numbers: needs an ear.
  - Angle tags are ignored: `<whisper>` `<soft>` `<loud>` `<slow>` `<emphasis>` (the `<whisper>` part even came out louder). `<fast>`, `<higher-pitch>` not tested (no speed-up or pitch anyway).
- Run one job at a time, though the plan allows 3. The server names a file by the second it is made: two jobs in the same second share one file, and one gets the other's audio (seen with 3 parallel jobs). The script checks `history` after each job and stops with a WARNING on a shared file.
- The same text and voice gave byte-identical audio a second time. To get a different take, change the text a little.
- Output is WAV 44.1 kHz mono, raw about −17 LUFS: bring to −14 in the mix.
- No word timings: use the `groq-whisper` skill.
- Files sit on Dropbox; Python's download often stops at 256 KB. The script resumes with a Range request (tested, same bytes as curl); else `job <log_id> --download` (0 credits).
- `/api/tts` is not retried on a server error (the job may already be charged): check `history` first.
- Music, sound-effect and image links are temporary Dropbox files: the scripts download at once.
- Note: avoid `--pitch` or speed above 1.0 if preserving natural voice timbre.
