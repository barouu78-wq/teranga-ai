// Ne modifier ni Expo Go ni la fiche existante de Google Play.
module.exports=({config})=>{
  if(process.env.APP_VARIANT!=='preview')return config;
  return {
    ...config,
    name:'Teranga Test',
    android:{...config.android,package:'fr.terangaai.preview'},
    ios:{...config.ios,bundleIdentifier:'fr.terangaai.preview'}
  };
};
