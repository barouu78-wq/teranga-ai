import React from 'react';
import {Alert,AppState} from 'react-native';
import {act,fireEvent,render,screen,waitFor} from '@testing-library/react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import Documents from '../../src/Documents.jsx';

jest.mock('@react-native-async-storage/async-storage',()=>
  require('@react-native-async-storage/async-storage/jest/async-storage-mock'));
// Seuls les modules natifs du téléphone sont simulés.
jest.mock('react-native-webview',()=>({WebView:()=>null}));
jest.mock('expo-print',()=>({}));
jest.mock('expo-sharing',()=>({}));
jest.mock('expo-file-system',()=>({File:class{},Paths:{cache:''},Directory:class{exists=false;}}));
jest.mock('../../src/MediaTools',()=>({__esModule:true,default:()=>null,pickPortrait:jest.fn()}));

const key='teranga.candidature.v1';
let background;
beforeEach(async()=>{
  await AsyncStorage.clear();
  jest.spyOn(AppState,'addEventListener').mockImplementation((_,listener)=>{
    background=()=>listener('background');
    return {remove(){}};
  });
});
afterEach(()=>jest.restoreAllMocks());

const name=()=>screen.findByTestId('candidature-nom');
const type=async(id,value)=>fireEvent.changeText(await screen.findByTestId(id),value);

test('Le CV commencé est retrouvé après la fermeture forcée de l’application',async()=>{
  const first=await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa Ndiaye');
  await type('candidature-poste','Comptable');
  await type('candidature-parcours','Stage de 6 mois.');
  await fireEvent.press(screen.getByText('Prévisualiser sans IA'));
  await type('candidature-apercu','Mon CV corrigé');
  await act(async()=>background());
  await first.unmount();

  await render(<Documents close={()=>{}}/>);
  expect((await name()).props.value).toBe('Awa Ndiaye');
  expect(screen.getByText(/Brouillon retrouvé/)).toBeTruthy();
  await fireEvent.press(screen.getByText('Reprendre mon CV'));
  expect(screen.getByTestId('candidature-apercu').props.value).toBe('Mon CV corrigé');
});

test('La saisie est gardée sans attendre le passage en arrière-plan',async()=>{
  await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa');
  await waitFor(async()=>expect(await AsyncStorage.getItem(key)).toContain('Awa'),{timeout:3000});
});

test('Quitter la candidature efface le brouillon du téléphone',async()=>{
  const close=jest.fn();
  jest.spyOn(Alert,'alert').mockImplementation((_,__,buttons)=>buttons?.find(b=>b.text==='Quitter')?.onPress());
  const first=await render(<Documents close={close}/>);
  await type('candidature-nom','Awa Ndiaye');
  await act(async()=>background());
  expect(await AsyncStorage.getItem(key)).toContain('Awa Ndiaye');
  await fireEvent.press(screen.getByText('Retour'));
  expect(close).toHaveBeenCalledTimes(1);
  await first.unmount();

  await render(<Documents close={()=>{}}/>);
  expect((await name()).props.value).toBe('');
  expect(await AsyncStorage.getItem(key)).toBeNull();
});

test('Un stockage en panne laisse le formulaire utilisable et prévient',async()=>{
  AsyncStorage.getItem.mockImplementationOnce(()=>Promise.reject(Error('disque')));
  AsyncStorage.setItem.mockImplementationOnce(()=>Promise.reject(Error('disque')));
  await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa');
  await act(async()=>background());
  expect(await screen.findByText(/n’a pas pu être gardé/)).toBeTruthy();
  expect((await name()).props.value).toBe('Awa');
});

test('Quitter efface la reprise automatique et conserve le CV enregistré avec son modèle',async()=>{
  jest.spyOn(Alert,'alert').mockImplementation((_,__,buttons)=>buttons?.find(b=>['Enregistrer','Quitter','Effacer'].includes(b.text))?.onPress());
  const first=await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa Exemple');
  await type('candidature-poste','Vente');
  await type('candidature-parcours','Stage');
  await fireEvent.press(screen.getByLabelText('Campus'));
  await fireEvent.press(screen.getByText('Prévisualiser sans IA'));
  await type('candidature-apercu','CV corrigé');
  await fireEvent.press(screen.getByText('Enregistrer une copie sur ce téléphone'));
  await fireEvent.press(screen.getByText('Retour'));
  await fireEvent.press(screen.getByText('Retour'));
  await first.unmount();
  await render(<Documents close={()=>{}}/>);
  expect((await name()).props.value).toBe('');
  await fireEvent.press(await screen.findByText('Ouvrir le CV enregistré'));
  expect(screen.getByTestId('candidature-apercu').props.value).toBe('CV corrigé');
  expect(screen.getByLabelText('Campus').props.accessibilityState.checked).toBe(true);
  await fireEvent.press(screen.getByText('Retour'));
  await fireEvent.press(screen.getByText('Effacer la copie enregistrée'));
  await waitFor(()=>expect(screen.queryByText('Ouvrir le CV enregistré')).toBeNull());
});
