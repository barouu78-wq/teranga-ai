import './coffreMock';
import React from 'react';
import {Alert} from 'react-native';
import {fireEvent,render} from '@testing-library/react-native';
import PracticalScreen from '../../src/PracticalScreen';
import TripScreen from '../../src/TripScreen';
import Documents from '../../src/Documents';
import * as Coffre from '../../src/coffre';
const {setLanguage}=require('../../src/langue');

jest.mock('react-native-webview',()=>({WebView:jest.fn(()=>null)}));
jest.mock('expo-speech',()=>({stop:jest.fn()}));
jest.mock('expo-print',()=>({}));
jest.mock('expo-sharing',()=>({}));
jest.mock('expo-file-system',()=>({File:class{},Directory:class{exists=false;},Paths:{cache:{uri:'file:///cache/'}}}));
jest.mock('@react-native-community/datetimepicker',()=>()=>null);
jest.mock('../../src/MediaTools',()=>({__esModule:true,default:()=>null,pickPortrait:jest.fn()}));

const french=/[éèêàùçôîœ]|\b(?:Retour|Lecture|Choisi|Ton|Tes|avec|pour|les|des|une)\b/;
// Données et exemples laissés en français : noms de lieux, modèles de document, amorces de lettre.
const allowed=/^(?:Thiès|Kédougou|Sédhiou|Saint-Louis|The Petite-Côte.*|.*Élégant|.*Créatif|.*Océan|E\.g\. .*)$/;
function texts(node,out=[]){
  if(typeof node==='string')out.push(node);
  else if(Array.isArray(node))node.forEach(x=>texts(x,out));
  else if(node){
    for(const key of ['accessibilityLabel','placeholder'])if(node.props?.[key])out.push(node.props[key]);
    if(node.children)out.push(node.children.filter(x=>typeof x==='string').join(''));
    texts((node.children||[]).filter(x=>typeof x!=='string'),out);
  }
  return out;
}
const left=view=>texts(view.toJSON()).filter(x=>french.test(x)&&!allowed.test(x));
beforeEach(()=>setLanguage('en'));
afterEach(()=>{setLanguage('fr');jest.restoreAllMocks();});

test('Le convertisseur et le voyage s’affichent en anglais, mais envoient les valeurs attendues par le site',async()=>{
  const money=await render(<PracticalScreen kind="money" close={()=>{}}/>);
  expect(money.getByText('Amount in euros')).toBeTruthy();
  expect(left(money)).toEqual([]);
  const trip=await render(<TripScreen close={()=>{}} profile="Voyageur" lang="en"/>);
  expect(left(trip)).toEqual([]);
  await fireEvent.press(trip.getByText('Luxury'));
  await fireEvent.press(trip.getByText('Create my itinerary'));
  expect(trip.getByText('Check the dates, in DD/MM/YYYY format.')).toBeTruthy();
  await fireEvent.changeText(trip.getByLabelText('Departure'),'31122027');
  await fireEvent.changeText(trip.getByLabelText('Planned return'),'02012028');
  await fireEvent.press(trip.getByText('Create my itinerary'));
  const {WebView}=require('react-native-webview');
  const sent=WebView.mock.calls.at(-1)[0].injectedJavaScript;
  expect(sent).toContain('Luxe');
  expect(sent).not.toContain('Luxury');
  expect(trip.getByText('Teranga is preparing your itinerary…')).toBeTruthy();
});

test('La candidature s’affiche en anglais et annonce des documents en français',async()=>{
  const view=await render(<Documents close={()=>{}}/>);
  expect(await view.findByText('My CV')).toBeTruthy();
  expect(view.getByText(/Both documents are written in French/)).toBeTruthy();
  expect(left(view)).toEqual([]);
  await fireEvent.press(view.getByText('Preview without AI'));
  expect(view.getByText('Enter your first and last name.')).toBeTruthy();
});

test('La confirmation d’effacement est traduite',()=>{
  const alert=jest.spyOn(Alert,'alert').mockImplementation(()=>{});
  Coffre.confirmErase(()=>{});
  expect(alert.mock.calls[0][0]).toBe('Delete my personal data?');
  expect(alert.mock.calls[0][2].map(x=>x.text)).toEqual(['Cancel','Delete']);
});
