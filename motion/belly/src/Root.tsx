import {Composition} from 'remotion';
import {Reel} from './Reel';
import {Cover} from './Cover';
import {DUR, FPS} from './lib';
// one project, two reels: copy main.json or friend.json (from tools/prep_belly_motion.py) to src/gen/timeline.json before rendering
export const Root = () => (
  <>
    <Composition id="Reel" component={Reel} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} />
    <Composition id="ReelClean" component={Reel} defaultProps={{clean: true}} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} />
    <Composition id="CoverMain" component={Cover} defaultProps={{kind: 'main'}} durationInFrames={1} fps={FPS} width={1080} height={1920} />
    <Composition id="CoverFriend" component={Cover} defaultProps={{kind: 'friend'}} durationInFrames={1} fps={FPS} width={1080} height={1920} />
  </>
);
