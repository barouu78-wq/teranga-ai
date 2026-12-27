import React from 'react';
import Svg, {Path, Circle, Rect, G, Defs, LinearGradient, Stop} from 'react-native-svg';

// Illustration originale de la côte, sans photo attribuée à un lieu.
export default function Baie(){
  return <Svg width="100%" height={146} viewBox="0 0 360 146" preserveAspectRatio="xMidYMax slice" accessible={false}>
    <Defs>
      <LinearGradient id="ciel" x1="0%" y1="0%" x2="0%" y2="100%">
        <Stop offset="0" stopColor="#0B3938"/><Stop offset=".54" stopColor="#297970"/><Stop offset="1" stopColor="#FFD39C"/>
      </LinearGradient>
    </Defs>
    <Rect width="360" height="146" fill="url(#ciel)"/>
    <Circle cx="263" cy="68" r="36" fill="#FFC870"/>
    <Path d="M0 62L18 60L37 65L56 52L91 61L120 79L155 84L191 96H0Z" fill="#174B49"/>
    <Path d="M0 57L31 68L68 66L122 86L146 96H0Z" fill="#092E30"/>
    <G fill="#FFF2CD"><Path d="M49 57L52 22H60L63 57ZM50 21L56 15L62 21Z"/>
      <Path fill="#D35B37" d="M51 31H61L62 38H50ZM48 24H64V27H48Z"/>
    </G>
    <Path d="M0 95H360V146H0Z" fill="#167977"/>
    <Path d="M226 96H296L273 99L287 102L241 103L250 100ZM235 109L281 107L270 111ZM243 117H264L249 120Z" fill="#FFD398"/>
    <Path d="M0 113Q54 104 155 116T360 110V146H0Z" fill="#105955"/>
    <Path d="M360 91Q336 91 312 103Q287 115 320 117L360 120V146H155Q179 130 255 127Q340 124 290 119Q249 113 322 93Z" fill="#F4B67D"/>
    <Path d="M85 102Q132 111 184 97L168 111Q103 120 85 102Z" fill="#F77848"/>
    <Path d="M89 104Q137 114 179 101L172 108Q132 118 98 110Z" fill="#FCD36C"/>
    <Path d="M117 103V90L161 121M115 33Q120 31 125 36Q130 30 136 31M147 46Q151 43 155 47Q159 42 163 43" stroke="#092E30" strokeWidth="2" fill="none"/>
    <Path d="M0 124L68 119L30 126ZM75 135L174 129L130 135ZM169 121L217 118L195 122Z" fill="#409087"/>
  </Svg>;
}
