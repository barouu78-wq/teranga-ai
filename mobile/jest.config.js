// Tests des écrans (npm run test:ecrans). La logique sans écran reste dans node --test.
module.exports={
  preset:'@react-native/jest-preset',
  testMatch:['<rootDir>/tests/ecrans/**/*.test.jsx'],
  // Preset donné ici et non dans babel.config.js : Metro garde sa configuration.
  transform:{'\\.[jt]sx?$':['babel-jest',{presets:['babel-preset-expo']}]}
};
