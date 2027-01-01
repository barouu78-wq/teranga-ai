// Seules les interfaces natives sont remplacées. Le chiffrement reste un AES-GCM réel.
globalThis.TextEncoder??=require('node:util').TextEncoder;
globalThis.TextDecoder??=require('node:util').TextDecoder;
jest.mock('expo-secure-store',()=>{
  let secret=null;
  return {getItemAsync:jest.fn(async()=>secret),setItemAsync:jest.fn(async(_,value)=>{secret=value;}),
    deleteItemAsync:jest.fn(async()=>{secret=null;})};
});
jest.mock('expo-crypto',()=>{
  const crypto=require('node:crypto');
  return {
    AESKeySize:{AES256:256},
    AESEncryptionKey:{
      generate:async()=>({encoded:async()=>crypto.randomBytes(32).toString('base64')}),
      import:async value=>Buffer.from(value,'base64')
    },
    AESSealedData:{fromCombined:value=>Buffer.from(value,'base64')},
    aesEncryptAsync:async(data,key,{additionalData})=>{
      const iv=crypto.randomBytes(12);
      const cipher=crypto.createCipheriv('aes-256-gcm',key,iv);
      cipher.setAAD(additionalData);
      const bytes=Buffer.concat([iv,cipher.update(data),cipher.final(),cipher.getAuthTag()]);
      return {combined:async()=>bytes.toString('base64')};
    },
    aesDecryptAsync:async(data,key,{additionalData})=>{
      const cipher=crypto.createDecipheriv('aes-256-gcm',key,data.subarray(0,12));
      cipher.setAAD(additionalData);
      cipher.setAuthTag(data.subarray(-16));
      return Buffer.concat([cipher.update(data.subarray(12,-16)),cipher.final()]);
    }
  };
});
jest.mock('@react-native-async-storage/async-storage',()=>
  require('@react-native-async-storage/async-storage/jest/async-storage-mock'));
