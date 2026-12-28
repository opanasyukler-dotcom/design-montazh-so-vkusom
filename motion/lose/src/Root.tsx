import {Composition} from 'remotion';
import {Reel} from './Reel';
import {Cover} from './Cover';
import {DUR, FPS} from './lib';
// copy timeline.json from tools/prep_lose_motion.py to src/gen/timeline.json before rendering
export const Root = () => (
  <>
    <Composition id="Reel" component={Reel} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} />
    <Composition id="ReelClean" component={Reel} defaultProps={{clean: true}} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} />
    <Composition id="ReelMirror" component={Reel} defaultProps={{mirror: true}} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} />
    <Composition id="Cover" component={Cover} durationInFrames={1} fps={FPS} width={1080} height={1920} />
  </>
);
