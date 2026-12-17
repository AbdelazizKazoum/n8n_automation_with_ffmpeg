const fs = require("node:fs/promises");
const path = require("node:path");
const { promisify } = require("node:util");
const run = promisify(require("node:child_process").execFile);
const binary = require("ffmpeg-static");

const inbox = "/data/inbox";
const videos = "/data/videos";
const observed = new Map();
let busy = false;

async function ffmpeg(args) {
  await run(binary, [
    "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
    "-protocol_whitelist", "file,pipe", ...args
  ], { timeout: 3500000 });
}

async function render(dir, images, audios, work) {
  const audio = path.join(work, "sound.m4a");
  const filters = audios.map((_, i) =>
    `[${i}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a${i}]`);
  const inputs = audios.map((_, i) => `[a${i}]`).join("");
  filters.push(`${inputs}concat=n=${audios.length}:v=0:a=1[sound]`);
  await ffmpeg([
    ...audios.flatMap(name => ["-i", path.join(dir, name)]),
    "-filter_complex", filters.join(";"), "-map", "[sound]",
    "-c:a", "aac", "-b:a", "192k", audio
  ]);
  const cover = images.find(name => /^cover\./i.test(name)) || images[0];
  const output = path.join(work, "video.mp4");
  await ffmpeg([
    "-loop", "1", "-framerate", "30", "-i", path.join(dir, cover), "-i", audio,
    "-map", "0:v:0", "-map", "1:a:0",
    "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p",
    "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-tune", "stillimage",
    "-c:a", "copy", "-movflags", "+faststart", "-shortest", "-abort_on", "empty_output_stream", output
  ]);
  return output;
}

async function snapshot(dir) {
  const names = (await fs.readdir(dir, { withFileTypes: true }))
    .filter(f => f.isFile() && !f.name.startsWith(".")).map(f => f.name)
    .sort((a,b) => a.localeCompare(b, "en", { numeric: true }));
  const images = names.filter(n => /\.(jpe?g|png|webp)$/i.test(n));
  const audios = names.filter(n => /\.(wav|mp3|m4a|aac|ogg|flac)$/i.test(n));
  const signature = JSON.stringify(await Promise.all([...images, ...audios].map(async name => {
    const stat = await fs.lstat(path.join(dir, name));
    return [name, stat.size, stat.mtimeMs];
  })));
  return { images, audios, signature };
}

async function next() {
  await Promise.all([inbox, videos].map(dir => fs.mkdir(dir, {recursive:true})));
  const existing = new Set(await fs.readdir(videos));
  const projects = await fs.readdir(inbox, {withFileTypes:true});
  for (const project of projects) {
    const name = project.name;
    if (!project.isDirectory() || name.startsWith(".") || existing.has(name + ".mp4")) continue;
    const dir = path.join(inbox, name);
    const { images, audios, signature } = await snapshot(dir);
    if (!images.length || !audios.length) continue;
    const prior = observed.get(name);
    if (prior?.signature !== signature) {
      observed.set(name, {signature, since: Date.now()});
      continue;
    }
    if (prior.failed || Date.now() - prior.since < 20000) continue;
    const work = await fs.mkdtemp(path.join(videos, ".render-"));
    const output = path.join(videos, name + ".mp4");
    const errorFile = path.join(videos, name + ".error.txt");
    try {
      const file = await render(dir, images, audios, work);
      if ((await snapshot(dir)).signature !== signature) {
        observed.delete(name);
        continue;
      }
      await fs.link(file, output);
      observed.delete(name);
      await fs.rm(errorFile, {force:true});
      return {status:"created", output};
    } catch (err) {
      prior.failed = true;
      await fs.writeFile(errorFile, err.stderr || err.message);
      throw err;
    } finally {
      await fs.rm(work, {recursive:true, force:true});
    }
  }
  return {status:"waiting"};
}

module.exports = async (_req, res) => {
  if (busy) return res.json({status:"busy"});
  busy = true;
  try {
    res.json(await next());
  } catch (err) {
    console.error(err);
    res.status(500).json({error:"Check /data/videos for render errors"});
  } finally {
    busy = false;
  }
};
