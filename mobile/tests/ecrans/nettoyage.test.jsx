import React from 'react';
import {fireEvent,render} from '@testing-library/react-native';
import MediaTools,{pickPortrait} from '../../src/MediaTools';
import * as Picker from 'expo-image-picker';
import * as Documents from 'expo-document-picker';
import {ImageManipulator} from 'expo-image-manipulator';
import {File} from 'expo-file-system';
const {cacheFile,docx}=require('../../src/media');

jest.mock('expo-audio',()=>({useAudioRecorder:()=>({}),RecordingPresets:{HIGH_QUALITY:{}},
  requestRecordingPermissionsAsync:jest.fn(),setAudioModeAsync:jest.fn()}));
jest.mock('expo-document-picker',()=>({getDocumentAsync:jest.fn()}));
jest.mock('expo-image-picker',()=>({launchImageLibraryAsync:jest.fn()}));
jest.mock('expo-image-manipulator',()=>({ImageManipulator:{manipulate:jest.fn()},SaveFormat:{JPEG:'jpeg'}}));
jest.mock('expo-file-system',()=>({File:jest.fn(),Paths:{cache:{uri:'file:///app/cache/'}}}));
jest.mock('expo-speech',()=>({stop:jest.fn()}));

let deleted;
let jpeg;
beforeEach(()=>{
  deleted=[];
  jpeg={uri:'file:///app/cache/ImageManipulator/processed.jpg',base64:'YWJj'};
  File.mockImplementation(uri=>({uri,size:4,base64:async()=>'YWJj',delete:()=>deleted.push(uri)}));
  Picker.launchImageLibraryAsync.mockResolvedValue({canceled:false,assets:[{
    uri:'file:///app/cache/ImagePicker/selected.jpg',width:800,height:600
  }]});
  const image={saveAsync:jest.fn(async()=>jpeg)};
  const crop={resize:jest.fn(()=>({renderAsync:async()=>image})),renderAsync:async()=>image};
  ImageManipulator.manipulate.mockReturnValue({crop:jest.fn(()=>crop),resize:jest.fn(()=>({renderAsync:async()=>image})),renderAsync:async()=>image});
});
afterEach(()=>jest.clearAllMocks());

test('La photo jointe et sa copie compressée sont nettoyées après sélection',async()=>{
  const view=await render(<MediaTools mode="file" close={()=>{}} attach={()=>{}} transcribe={()=>{}}/>);
  await fireEvent.press(view.getByText('Choisir une photo'));
  expect(deleted).toEqual([
    'file:///app/cache/ImageManipulator/processed.jpg',
    'file:///app/cache/ImagePicker/selected.jpg'
  ]);
});

test('Le portrait efface aussi la copie du sélecteur après création du CV',async()=>{
  await pickPortrait();
  expect(deleted).toEqual([
    'file:///app/cache/ImageManipulator/processed.jpg',
    'file:///app/cache/ImagePicker/selected.jpg'
  ]);
});

test('Un échec de conversion nettoie la sélection et la copie intermédiaire',async()=>{
  jpeg={uri:'file:///app/cache/ImageManipulator/processed.jpg',base64:''};
  const view=await render(<MediaTools mode="file" close={()=>{}} attach={()=>{}} transcribe={()=>{}}/>);
  await fireEvent.press(view.getByText('Choisir une photo'));
  expect(deleted).toEqual([
    'file:///app/cache/ImageManipulator/processed.jpg',
    'file:///app/cache/ImagePicker/selected.jpg'
  ]);
});

test('Les photos qui ne sont pas dans le cache de l’application ne sont pas supprimées',async()=>{
  Picker.launchImageLibraryAsync.mockResolvedValue({canceled:false,assets:[{
    uri:'file:///user/photos/original.jpg',width:800,height:600
  }]});
  const view=await render(<MediaTools mode="file" close={()=>{}} attach={()=>{}} transcribe={()=>{}}/>);
  await fireEvent.press(view.getByText('Choisir une photo'));
  expect(deleted).toEqual(['file:///app/cache/ImageManipulator/processed.jpg']);
});

test.each([
  ['CV.pdf','application/pdf'],
  ['CV.docx',docx]
])('La copie temporaire de %s est supprimée après lecture',async(name,mimeType)=>{
  const uri='file:///app/cache/DocumentPicker/6e5f.'+name.split('.').at(-1).toLowerCase();
  Documents.getDocumentAsync.mockResolvedValue({canceled:false,assets:[{
    uri,name,mimeType
  }]});
  const view=await render(<MediaTools mode="file" close={()=>{}} attach={()=>{}} transcribe={()=>{}}/>);
  await fireEvent.press(view.getByText('PDF ou Word (.docx)'));
  expect(deleted).toContain(uri);
});

test('Le nettoyage se limite aux fichiers sous le cache de l’application',()=>{
  const root='file:///app/cache/';
  expect(cacheFile(root,'file:///app/cache/ImagePicker/selected.jpg')).toBe(true);
  expect(cacheFile(root,'file:///app/cache-other/selected.jpg')).toBe(false);
  expect(cacheFile(root,'file:///user/photos/original.jpg')).toBe(false);
  expect(cacheFile(root,'file:///app/cache/../photos/original.jpg')).toBe(false);
  expect(cacheFile(root,'file:///app/cache/%2e%2e/photos/original.jpg')).toBe(false);
  expect(cacheFile(root,'content://photos/original.jpg')).toBe(false);
});
