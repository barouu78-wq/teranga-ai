import './coffreMock';
import React from 'react';
import {Alert,AppState} from 'react-native';
import {act,fireEvent,render,screen,waitFor} from '@testing-library/react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import Documents,{cleanExports} from '../../src/Documents.jsx';
import {File,Directory} from 'expo-file-system';

import * as Coffre from '../../src/coffre';
// Seuls les modules natifs du téléphone sont simulés.
jest.mock('react-native-webview',()=>({WebView:()=>null}));
jest.mock('expo-print',()=>({printToFileAsync:jest.fn()}));
jest.mock('expo-sharing',()=>({isAvailableAsync:jest.fn(),shareAsync:jest.fn()}));
jest.mock('expo-file-system',()=>({
  File:class{constructor(name){this.name=name;}delete=jest.fn();},
  Paths:{cache:{uri:'file:///cache/'}},
  Directory:class{static files=[];exists=true;list(){return this.constructor.files;}}
}));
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

test('La purge explicite retire aussi les PDF de partage récents, sans toucher aux autres fichiers',()=>{
  const recent=new File('CV-'+Date.now()+'.pdf'),other=new File('original.pdf');
  Directory.files=[recent,other];
  try{
    cleanExports();
    expect(recent.delete).not.toHaveBeenCalled();
    cleanExports(true);
    expect(recent.delete).toHaveBeenCalledTimes(1);
    expect(other.delete).not.toHaveBeenCalled();
  }finally{Directory.files=[];}
});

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

test('Un ancien brouillon est chiffré sans perdre son texte à la réouverture',async()=>{
  const original=JSON.stringify({form:{nom:'Élodie Exemple'},versionPrecedente:1});
  await AsyncStorage.setItem(key,original);
  const first=await render(<Documents close={()=>{}}/>);
  expect((await name()).props.value).toBe('Élodie Exemple');
  await act(async()=>background());
  expect(await AsyncStorage.getItem(key)).not.toContain('Élodie Exemple');
  expect(await Coffre.getItem(key)).toBe(original);
  await first.unmount();
  await render(<Documents close={()=>{}}/>);
  expect((await name()).props.value).toBe('Élodie Exemple');
});

test('La saisie est gardée sans attendre le passage en arrière-plan',async()=>{
  await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa');
  await waitFor(async()=>expect(await Coffre.getItem(key)).toContain('Awa'),{timeout:3000});
});

test('Fermer l’écran conserve la dernière saisie sans attendre la sauvegarde différée',async()=>{
  const first=await render(<Documents close={()=>{}}/>);
  await name();
  jest.useFakeTimers();
  try{
    await type('candidature-nom','Awa dernière saisie');
    await first.unmount();
    expect(await Coffre.getItem(key)).toContain('Awa dernière saisie');
  }finally{jest.useRealTimers();}
});

test('Quitter la candidature efface le brouillon du téléphone',async()=>{
  const close=jest.fn();
  jest.spyOn(Alert,'alert').mockImplementation((_,__,buttons)=>buttons?.find(b=>b.text==='Quitter')?.onPress());
  const first=await render(<Documents close={close}/>);
  await type('candidature-nom','Awa Ndiaye');
  await act(async()=>background());
  expect(await Coffre.getItem(key)).toContain('Awa Ndiaye');
  await fireEvent.press(screen.getByText('Retour'));
  expect(close).toHaveBeenCalledTimes(1);
  await first.unmount();

  await render(<Documents close={()=>{}}/>);
  expect((await name()).props.value).toBe('');
  expect(await AsyncStorage.getItem(key)).toBeNull();
});

test('Un stockage en panne laisse le formulaire utilisable et prévient',async()=>{
  AsyncStorage.setItem.mockImplementationOnce(()=>Promise.reject(Error('disque')));
  await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa');
  await act(async()=>background());
  expect(await screen.findByText(/n’a pas pu être gardé/)).toBeTruthy();
  expect((await name()).props.value).toBe('Awa');
});

test('Une sauvegarde échouée est retentée en arrière-plan sans nouvelle saisie',async()=>{
  await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa');
  AsyncStorage.setItem.mockRejectedValueOnce(Error('disque'));
  await act(async()=>background());
  expect(await screen.findByText(/n’a pas pu être gardé/)).toBeTruthy();
  await act(async()=>background());
  expect(await Coffre.getItem(key)).toContain('Awa');
  expect(screen.queryByText(/n’a pas pu être gardé/)).toBeNull();
});

test('Une lecture en panne ne supprime pas les deux brouillons et permet de les retrouver',async()=>{
  const raw=JSON.stringify({form:{nom:'Awa'},drafts:{
    cv:{text:'CV corrigé',original:'CV initial',origin:'cv'},
    lettre:{text:'Lettre corrigée',original:'Lettre initiale',origin:'lettre'}
  },styles:{cv:'campus',lettre:'ocean'},colors:{cv:'prune',lettre:'sapin'}});
  await AsyncStorage.setItem(key,raw);
  AsyncStorage.getItem.mockRejectedValueOnce(Error('disque'));
  await render(<Documents close={()=>{}}/>);
  expect(await screen.findByText('Réessayer la lecture')).toBeTruthy();
  await act(async()=>background());
  expect(await AsyncStorage.getItem(key)).toBe(raw);
  expect(screen.queryByTestId('candidature-nom')).toBeNull();
  await fireEvent.press(screen.getByText('Réessayer la lecture'));
  expect((await name()).props.value).toBe('Awa');
  await fireEvent.press(screen.getByText('Reprendre mon CV'));
  expect(screen.getByTestId('candidature-apercu').props.value).toBe('CV corrigé');
  expect(screen.getByLabelText('Saloum').props.accessibilityState.checked).toBe(true);
  await fireEvent.press(screen.getByText('Reprendre ma lettre'));
  expect(screen.getByTestId('candidature-apercu').props.value).toBe('Lettre corrigée');
  expect(screen.getByLabelText('Corniche').props.accessibilityState.checked).toBe(true);
});

test('Un brouillon illisible ne peut être effacé qu’après confirmation',async()=>{
  await AsyncStorage.setItem(key,'{');
  const alert=jest.spyOn(Alert,'alert').mockImplementation(()=>{});
  await render(<Documents close={()=>{}}/>);
  const reset=await screen.findByText('Effacer le brouillon illisible');
  await fireEvent.press(reset);
  expect(alert.mock.calls.at(-1)[2]).toContainEqual(expect.objectContaining({style:'cancel'}));
  await act(async()=>background());
  expect(await AsyncStorage.getItem(key)).toBe('{');
  await act(async()=>alert.mock.calls.at(-1)[2].find(b=>b.style==='destructive').onPress());
  expect((await name()).props.value).toBe('');
  expect(await AsyncStorage.getItem(key)).toBeNull();
});

test('Un échec d’effacement garde la candidature ouverte et permet de réessayer',async()=>{
  const close=jest.fn();
  jest.spyOn(Alert,'alert').mockImplementation((_,__,buttons)=>buttons?.find(b=>b.text==='Quitter')?.onPress());
  await render(<Documents close={close}/>);
  await type('candidature-nom','Awa');
  await act(async()=>background());
  AsyncStorage.removeItem.mockRejectedValueOnce(Error('disque'));
  await fireEvent.press(screen.getByText('Retour'));
  expect(close).not.toHaveBeenCalled();
  expect((await name()).props.value).toBe('Awa');
  expect(await Coffre.getItem(key)).toContain('Awa');
  await fireEvent.press(screen.getByText('Retour'));
  await waitFor(()=>expect(close).toHaveBeenCalledTimes(1));
  expect(await AsyncStorage.getItem(key)).toBeNull();
});

test('Quitter efface la reprise automatique et conserve le CV enregistré avec son modèle',async()=>{
  jest.spyOn(Alert,'alert').mockImplementation((_,__,buttons)=>buttons?.find(b=>['Enregistrer','Quitter','Effacer'].includes(b.text))?.onPress());
  const first=await render(<Documents close={()=>{}}/>);
  await type('candidature-nom','Awa Exemple');
  await type('candidature-poste','Vente');
  await type('candidature-parcours','Stage');
  await fireEvent.press(screen.getByLabelText('Saloum'));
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
  expect(screen.getByLabelText('Saloum').props.accessibilityState.checked).toBe(true);
  await fireEvent.press(screen.getByText('Retour'));
  await fireEvent.press(screen.getByText('Effacer la copie enregistrée'));
  await waitFor(()=>expect(screen.queryByText('Ouvrir le CV enregistré')).toBeNull());
});

test('Un long CV sur iPhone est imprimé deux fois, la seconde avec des marges',async()=>{
  const {Platform}=require('react-native');
  const Print=require('expo-print'),Sharing=require('expo-sharing');
  Sharing.isAvailableAsync.mockResolvedValue(true);
  Print.printToFileAsync.mockResolvedValue({uri:'file:///autre/a.pdf',numberOfPages:2});
  const before=Platform.OS;
  try{
    for(const [os,count] of [['ios',2],['android',1]]){
      Platform.OS=os;Print.printToFileAsync.mockClear();
      await AsyncStorage.clear();
      await AsyncStorage.setItem(key,JSON.stringify({form:{nom:'Awa'},drafts:{cv:{text:'Awa\n\nVente',original:'',origin:'cv',context:''}},styles:{cv:'manjak'}}));
      const view=await render(<Documents close={()=>{}}/>);
      await fireEvent.press(await view.findByText('Reprendre mon CV'));
      const alert=jest.spyOn(Alert,'alert').mockImplementation((_,__,buttons)=>buttons?.find(b=>b.text==='Partager cet aperçu')?.onPress());
      await fireEvent.press(view.getByText('Partager ou enregistrer le PDF'));
      await waitFor(()=>expect(Print.printToFileAsync).toHaveBeenCalledTimes(count));
      expect(Print.printToFileAsync.mock.calls.at(-1)[0].margins).toEqual(os==='ios'?{top:40,bottom:40,left:0,right:0}:undefined);
      await act(async()=>{});
      alert.mockRestore();
      await view.unmount();
    }
  }finally{Platform.OS=before;}
});
