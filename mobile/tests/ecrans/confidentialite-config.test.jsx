const config=require('../../app.json').expo;

const plugins=new Map(config.plugins.map(plugin=>Array.isArray(plugin)?plugin:[plugin,{}]));

test('Les sauvegardes Android sont coupées pour le stockage personnel',()=>{
  expect(config.android.allowBackup).toBe(false);
  expect(config.android.blockedPermissions).toContain('android.permission.ACCESS_BACKGROUND_LOCATION');
  expect(plugins.get('expo-secure-store')).toEqual(expect.objectContaining({configureAndroidBackup:false}));
});

test('Les permissions restent limitées au micro, à la photo choisie et à la position au premier plan',()=>{
  expect(plugins.get('expo-audio')).toEqual(expect.objectContaining({
    recordAudioAndroid:true,enableBackgroundRecording:false,enableBackgroundPlayback:false
  }));
  expect(plugins.get('expo-image-picker')).toEqual(expect.objectContaining({
    cameraPermission:false
  }));
  expect(plugins.get('expo-image-picker')).not.toHaveProperty('microphonePermission');
  expect(config.plugins.findIndex(x=>Array.isArray(x)&&x[0]==='expo-image-picker'))
    .toBeLessThan(config.plugins.findIndex(x=>Array.isArray(x)&&x[0]==='expo-audio'));
  expect(plugins.get('expo-location')).toEqual(expect.objectContaining({
    isAndroidBackgroundLocationEnabled:false,isAndroidForegroundServiceEnabled:false,
    locationAlwaysPermission:false,locationAlwaysAndWhenInUsePermission:false,
    isIosBackgroundLocationEnabled:false,motionUsagePermission:false,locationFullAccuracyPermission:false
  }));
});
