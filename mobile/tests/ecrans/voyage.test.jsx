import './coffreMock';
import React from 'react';
import {Alert,AppState} from 'react-native';
import Storage from '@react-native-async-storage/async-storage';
import * as Coffre from '../../src/coffre';
import {act,fireEvent,render,waitFor} from '@testing-library/react-native';
import * as Print from 'expo-print';
import TripScreen from '../../src/TripScreen.jsx';

jest.mock('expo-speech',()=>({stop:jest.fn(),speak:jest.fn()}));
jest.mock('expo-print',()=>({printAsync:jest.fn(async()=>{})}));
jest.mock('react-native-webview',()=>{
  const React=require('react');
  const {View}=require('react-native');
  return {WebView:props=>{
    globalThis.__deliverTripMessage=()=>props.onMessage({nativeEvent:{
      url:'https://teranga-ai.fr/csrf',data:JSON.stringify(globalThis.__tripResponses.shift())
    }});
    return React.createElement(View);
  }};
});
jest.mock('@react-native-community/datetimepicker',()=>{
  const React=require('react');
  const {Pressable,Text}=require('react-native');
  return {__esModule:true,default:props=>React.createElement(Pressable,{
    testID:'trip-date-picker',onPress:()=>props.onValueChange({type:'dismissed'},undefined)
  },React.createElement(Text,null,'Choisir une date'))};
});

const planKey='teranga.voyage.v1';
const saved={text:'Jour 1 · Dakar',start:'31/12/2027',end:'02/01/2028',plan:{days:[{title:'Dakar',region:'Dakar',morning:'Visite'}]}};
beforeEach(async()=>{await Storage.clear();});
afterEach(()=>jest.restoreAllMocks());

test('L’itinéraire est gardé chiffré sur le téléphone et retrouvé à la prochaine ouverture',async()=>{
  let leave;
  jest.spyOn(AppState,'addEventListener').mockImplementation((_,listener)=>{leave=()=>listener('background');return {remove(){}};});
  globalThis.__tripResponses=[{plan:{summary:'Séjour',days:[{title:'Dakar',region:'Dakar',morning:'Visite'}]}}];
  const view=await render(<TripScreen close={()=>{}} profile="Voyageur" lang="fr"/>);
  await fireEvent.changeText(view.getByLabelText('Départ'),'31122027');
  await fireEvent.changeText(view.getByLabelText('Retour prévu'),'02012028');
  await fireEvent.press(view.getByText('Créer mon itinéraire'));
  await act(async()=>globalThis.__deliverTripMessage());
  await act(async()=>leave());
  await waitFor(async()=>expect(await Storage.getItem(planKey)).toMatch(/^teranga:gcm:1:/));
  await view.unmount();
  const again=await render(<TripScreen close={()=>{}} profile="Voyageur" lang="fr"/>);
  await fireEvent.press(await again.findByText('Revoir mon itinéraire · 31/12/2027 → 02/01/2028'));
  expect(again.getByText(/Jour 1 · 31\/12\/2027 · Dakar/)).toBeTruthy();
});

test('Ouvrir puis quitter ne réécrit pas l’itinéraire, et sa suppression demande confirmation',async()=>{
  await Coffre.setItem(planKey,JSON.stringify(saved));
  const before=await Storage.getItem(planKey);
  const alert=jest.spyOn(Alert,'alert').mockImplementation(()=>{});
  const close=jest.fn();
  const view=await render(<TripScreen close={close} profile="Voyageur" lang="fr"/>);
  await view.findByText('Revoir mon itinéraire · 31/12/2027 → 02/01/2028');
  await fireEvent.press(view.getByText('Retour'));
  expect(close).toHaveBeenCalledTimes(1);
  expect(alert).not.toHaveBeenCalled();
  expect(await Storage.getItem(planKey)).toBe(before);
  await fireEvent.press(view.getByText('Supprimer cet itinéraire'));
  expect(await Storage.getItem(planKey)).toBe(before);
  await act(async()=>alert.mock.calls[0][2].find(b=>b.style==='destructive').onPress());
  expect(await Storage.getItem(planKey)).toBeNull();
  expect(view.queryByText(/Revoir mon itinéraire/)).toBeNull();
});

test('Annuler le calendrier de voyage ne valide pas une date vide',async()=>{
  const view=await render(<TripScreen close={()=>{}} profile="Voyageur" lang="fr"/>);
  await fireEvent.press(view.getAllByText('Calendrier')[0]);
  await fireEvent.press(view.getByTestId('trip-date-picker'));
  if(view.queryByText('Valider'))await fireEvent.press(view.getByText('Valider'));
  expect(view.queryByTestId('trip-date-picker')).toBeNull();
  expect(view.getByLabelText('Départ').props.value).toBe('');
});

test('Un échec de régénération garde les anciennes dates dans le PDF',async()=>{
  globalThis.__tripResponses=[
    {itinerary:'Séjour à Dakar.',plan:{summary:'Séjour',days:[{title:'Dakar',region:'Dakar',morning:'Visite'}]}},
    {error:503}
  ];
  Print.printAsync.mockClear();
  const view=await render(<TripScreen close={()=>{}} profile="Voyageur" lang="fr"/>);
  await fireEvent.changeText(view.getByLabelText('Départ'),'31122027');
  await fireEvent.changeText(view.getByLabelText('Retour prévu'),'02012028');
  await fireEvent.press(view.getByText('Créer mon itinéraire'));
  await act(async()=>globalThis.__deliverTripMessage());
  await fireEvent.press(view.getByText('Modifier mes choix'));
  await fireEvent.changeText(view.getByLabelText('Départ'),'10022028');
  await fireEvent.changeText(view.getByLabelText('Retour prévu'),'12022028');
  await fireEvent.press(view.getByText('Créer mon itinéraire'));
  await act(async()=>globalThis.__deliverTripMessage());
  await fireEvent.press(view.getByText('Revoir mon itinéraire · 31/12/2027 → 02/01/2028'));
  await fireEvent.press(view.getByText('Imprimer ou enregistrer en PDF'));
  expect(Print.printAsync).toHaveBeenCalledWith({html:expect.stringContaining('31/12/2027 → 02/01/2028')});
  expect(Print.printAsync.mock.calls[0][0].html).toContain('Jour 1 · 31/12/2027');
});
