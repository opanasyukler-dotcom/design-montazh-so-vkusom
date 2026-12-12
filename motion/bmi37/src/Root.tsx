import {Composition} from 'remotion';
import {Reel} from './Reel';
import {DUR, FPS} from './lib';
export const Root = () => <Composition id="Reel" component={Reel} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} />;
