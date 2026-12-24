// Local verification after encoding. Requires ffprobe and ffmpeg on PATH.
import { readFileSync, statSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';

const id = process.argv[2] ?? 'crest-01';
const config = JSON.parse(readFileSync('src/data/' + id + '.json', 'utf8'));
const media = 'public/media/' + config.id;
const probe = path => JSON.parse(execFileSync('ffprobe', [
  '-v','error','-select_streams','v:0','-show_entries','stream=width,height,duration,codec_name,nb_frames,r_frame_rate',
  '-of','json',path,
], {encoding:'utf8'})).streams[0];

assert.equal(config.id,id);
assert.equal(config.chapters[0].start,1);
assert.equal(new Set(config.chapters.map(ch => ch.id)).size,config.chapters.length);
for (const [i,ch] of config.chapters.entries()) {
  const end = config.chapters[i+1]?.start ?? config.frames + 1;
  assert.ok(ch.frame >= ch.start && ch.frame < end, ch.id);
  for (const language of ['en','ru']) assert.ok(ch.label[language] && ch.titleLine1[language]);
  const poster = probe(media + '/' + ch.id + '.jpg');
  assert.deepEqual([poster.width, poster.height], [1600, 900], ch.id + '.jpg');
  if (i >= 2) {
    const gal = probe(media + '/gallery/' + ch.id + '.jpg');
    assert.deepEqual([gal.width, gal.height], [1920, 1080], 'gallery/' + ch.id + '.jpg');
  }
}
for(const [i,[frame,percent]] of config.focus.entries()){
  assert.ok(percent >= 0 && percent <= 100 && frame <= config.frames);
  if(i) assert.ok(frame > config.focus[i-1][0]);
}
for (const [name, w, h] of [['route', 1440, 810], ['portrait', 640, 720]]) {
  const path = media + '/' + name + '.mp4';
  const s = probe(path);
  assert.equal(s.codec_name, 'h264');
  assert.equal(Number(s.nb_frames), config.frames);
  assert.equal(s.width, w);
  assert.equal(s.height, h);
  assert.equal(Number(s.duration),config.frames/config.fps);
  assert.equal(s.r_frame_rate,config.fps + '/1');
  execFileSync('ffmpeg', ['-nostdin','-v','error','-xerror','-i',path,'-f','null','-']);
  console.log(name, s.width+'x'+s.height, s.nb_frames + ' frames', s.duration+' s', statSync(path).size+' bytes');
}
console.log(config.chapters.length, 'stops. All videos decoded. All stills present.');
