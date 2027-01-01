import React from 'react';
import {act,fireEvent,render} from '@testing-library/react-native';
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
