// 렌더링: node render.mjs [출력 파일]  (폴더 안에 설치된 FFmpeg를 사용한다)
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const env = {
  ...process.env,
  DO_NOT_TRACK: "1",
  HYPERFRAMES_NO_TELEMETRY: "1",
  HYPERFRAMES_FFMPEG_PATH: require("ffmpeg-static"),
  HYPERFRAMES_FFPROBE_PATH: require("@ffprobe-installer/ffprobe").path,
};
const out = process.argv[2] ?? "renders/race.mp4";
const r = spawnSync(`npx hyperframes render -o "${out}"`, { shell: true, stdio: "inherit", env, cwd: import.meta.dirname });
process.exit(r.status ?? 1);
