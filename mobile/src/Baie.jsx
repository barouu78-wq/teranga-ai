import React from 'react';
import { Image } from 'react-native';

// Illustration pré-rendue pour éviter de charger un analyseur SVG dans l’application.
export default function Baie(){
  return <Image source={require('./baie.png')} style={{width:'100%',aspectRatio:360/146,height:undefined}}
    resizeMode="cover" accessible={false}/>;
}
