// Tests des écrans (npm run test:ecrans). La logique sans écran reste dans node --test.
// Jest 29, version du preset de React Native 0.88. Expo conseille Jest 30 pour jest-expo, non utilisé ici,
// d’où expo.install.exclude dans package.json. À revoir à chaque changement de SDK.
module.exports={
  preset:'@react-native/jest-preset',
  testMatch:['<rootDir>/tests/ecrans/**/*.test.jsx'],
  setupFilesAfterEnv:['<rootDir>/tests/ecrans/setup.js'],
  // Preset donné ici et non dans babel.config.js : Metro garde sa configuration.
  transform:{'\\.[jt]sx?$':['babel-jest',{presets:['babel-preset-expo']}]}
};
