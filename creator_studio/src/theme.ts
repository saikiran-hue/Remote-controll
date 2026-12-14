import {loadFont as loadAnton} from '@remotion/google-fonts/Anton';
import {loadFont as loadInter} from '@remotion/google-fonts/Inter';
import {loadFont as loadJetBrainsMono} from '@remotion/google-fonts/JetBrainsMono';
import {loadFont as loadPlayfair} from '@remotion/google-fonts/PlayfairDisplay';

const anton = loadAnton('normal', {weights: ['400'], subsets: ['latin']});
const playfair = loadPlayfair('italic', {weights: ['400', '700'], subsets: ['latin']});
const inter = loadInter('normal', {weights: ['400', '700', '800', '900'], subsets: ['latin']});
const mono = loadJetBrainsMono('normal', {weights: ['400', '600', '700', '800'], subsets: ['latin']});

export const FONTS = {
  display: anton.fontFamily,
  serif: playfair.fontFamily,
  sans: inter.fontFamily,
  mono: mono.fontFamily,
} as const;

export const COLORS = {
  bg: '#080504',
  bgDeep: '#040202',
  saffron: '#F59E0B',
  saffronBright: '#FBBF24',
  crimson: '#EF4444',
  emerald: '#10B981',
  cream: '#FAF4EC',
  muted: '#C7B8A6',
  glassBg: 'rgba(18, 12, 9, 0.78)',
  glassBorder: 'rgba(245, 158, 11, 0.34)',
} as const;

export const EASE_ENTER = [0.16, 1, 0.3, 1] as const;
export const EASE_WHIP = [0.76, 0, 0.24, 1] as const;
export const SPRING_SNAPPY = {damping: 15, stiffness: 240, mass: 0.9} as const;
export const SPRING_HERO = {damping: 18, stiffness: 140, mass: 1.0} as const;
