import React from 'react';
import { Image } from 'react-native';

// Le panorama garde le phare et la pirogue visibles sur les écrans étroits.
export default function Baie(){
  return <Image source={require('./baie.png')} style={{width:'100%',height:undefined,aspectRatio:1080/438}}
    resizeMode="contain" accessible={false}/>;
}
