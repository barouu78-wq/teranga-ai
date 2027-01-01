import React from 'react';
import * as native from 'react-native';
import {fireEvent,render,screen} from '@testing-library/react-native';
import Gallery from '../../src/Gallery';

// Compilés avant le délai du premier test, comme dans setup.js.
const {Alert}=native;
void native.Modal;void native.Animated;

jest.mock('expo-image',()=>({Image:require('react-native').View}));
jest.mock('expo-network',()=>({useNetworkState:()=>({isConnected:true})}));
jest.mock('react-native-safe-area-context',()=>{
  const {View}=require('react-native');
  return {SafeAreaProvider:View,SafeAreaView:View};
});
jest.mock('react-native-webview',()=>({WebView:()=>null}));
jest.mock('expo-file-system',()=>({File:class{},Paths:{cache:{uri:'file:///cache/'}}}));
jest.mock('expo-sharing',()=>({}));
jest.mock('@react-native-async-storage/async-storage',()=>({
  getItem:async()=>null,setItem:async()=>{},removeItem:async()=>{}
}));
const assert=require('node:assert/strict');
const {photos}=require('../../src/chat');
const {snapshot,restorePhotos}=require('../../src/photoCache');
const {pages,entries}=require('../../src/directory');
const {catalogue}=require('../../src/guide');

const commons=name=>'https://commons.wikimedia.org/wiki/File:'+encodeURIComponent(name.replace(/ /g,'_'));
const image=(name,more={})=>({url:'https://upload.wikimedia.org/'+encodeURIComponent(name),page_url:commons(name),
  credit:'Wikimédia Commons',artist:'Manu25',license:'CC BY-SA 4.0',...more});
const kept=(key,...names)=>restorePhotos(snapshot(key,names.map(name=>image(name))),key).length;

test('Le crédit garde l’auteur, la licence et la fiche d’origine, dans le chat et la galerie',()=>{
  const source=image('Ile gorée.jpg');
  for(const [photo] of [photos(source),restorePhotos(snapshot('goree',[source]),'goree')]){
    assert.equal(photo.credit,'Wikimédia Commons · Manu25 · CC BY-SA 4.0');
    assert.equal(photo.page,commons('Ile gorée.jpg'));
  }
  assert.equal(photos(image('a.jpg',{artist:'',license:'Public domain'}))[0].credit,'Wikimédia Commons · Public domain');
  assert.equal(photos(image('a.jpg',{artist:'Un\n\nAuteur'}))[0].credit,'Wikimédia Commons · Un Auteur · CC BY-SA 4.0');
  assert.equal(photos({url:'https://a.fr/a.jpg'})[0].credit,'');
});
test('Seule une fiche de Wikimedia Commons peut être ouverte depuis une photo',()=>{
  for(const page_url of ['https://example.org/wiki/File:a','javascript:alert(1)','https://commons.wikimedia.org.example.org/wiki/File:a',null])
    assert.equal(photos({url:'https://a.fr/a.jpg',page_url})[0].page,'');
});
test('Les photos d’un autre lieu sont écartées de la fiche, pas du lieu qu’elles montrent',()=>{
  assert.equal(kept('cathedrale-dakar','Notre-Dame de Paris.jpg','Dakar cathedrale.jpg'),1);
  assert.equal(kept('notre-dame','Notre-Dame de Paris.jpg'),1);
  assert.equal(kept('matam-fleuve','Femmes de Polel pour le reboisement.jpg'),0);
});
test('Les photos de cadavres de Bakel n’apparaissent nulle part',()=>{
  const names=['Indigène Bakel - photo Joannès Barbier 1891.jpg','Joannès Barbier, « Les corps traînés au bord du fleuve.jpg'];
  assert.deepEqual(photos(names.map(name=>image(name))),[]);
  assert.equal(kept('bakel',...names,'Fort Faidherbe in Bakel.jpg'),1);
});
test('Une galerie gardée sans auteur ni licence est rechargée',()=>{
  const old=JSON.stringify({key:'goree',at:Date.now(),items:[{url:'https://a.fr/a.jpg',alt:'',credit:'Wikimédia Commons'}]});
  assert.deepEqual(restorePhotos(old,'goree'),[]);
});
test('Chaque choix de photo vise une fiche du guide, avec auteur, licence et fiche d’origine',()=>{
  const {choisies,illustration,exclues}=require('../../src/photosLieux.json');
  const keys=new Set(catalogue.Lieux.map(place=>place.key));
  for(const key of [...Object.keys(choisies),...illustration,...Object.keys(exclues)])assert.ok(keys.has(key),key);
  for(const [key,list] of Object.entries(choisies)){
    assert.ok(!illustration.includes(key),key);
    assert.equal(restorePhotos(snapshot(key,list),key).length,list.length,key);
    for(const x of list)assert.ok(x.artist&&x.license&&photos(x)[0].page,x.url);
  }
});
test('Le guide JOJ parle des Jeux au passé, sans billets ni programme du jour',()=>{
  const page=pages['/joj-dakar-2026'];
  const text=[page.intro,...entries('/joj-dakar-2026').flatMap(x=>[x.title,x.text])].join('\n');
  assert.match(text,/ont eu lieu du 31 octobre au 13 novembre 2026/);
  assert.match(text,/terminés/);
  assert.doesNotMatch(text,/billet|programme du jour|accueille\b|ont lieu|se dispute\b/i);
});

const page='https://commons.wikimedia.org/wiki/File:Ile_gor%C3%A9e.jpg';

test('La galerie affiche auteur et licence, et mène à la fiche d’origine après confirmation',async()=>{
  const alert=jest.spyOn(Alert,'alert').mockImplementation(()=>{});
  global.fetch=jest.fn(async()=>({ok:true,json:async()=>({images:[{url:'https://upload.wikimedia.org/a.jpg',alt:'Village',
    credit:'Wikimédia Commons',artist:'Manu25',license:'CC BY-SA 4.0',page_url:page}]})}));
  await render(<Gallery item={{key:'goree',title:'Île de Gorée',photo:'Gorée'}}/>);
  expect(await screen.findByText('Wikimédia Commons · Manu25 · CC BY-SA 4.0')).toBeTruthy();
  await fireEvent.press(screen.getByLabelText('Agrandir · Village'));
  expect(screen.getByText('Partager la photo')).toBeTruthy();
  await fireEvent.press(screen.getByText('Source et licence'));
  expect(alert.mock.calls[0][1]).toBe(page);
});
test('Un lieu aux photos choisies les montre sans chercher sur le site',async()=>{
  global.fetch=jest.fn();
  await render(<Gallery item={{key:'soumbedioune',title:'Soumbédioune',photo:'Soumbédioune'}}/>);
  expect(await screen.findByLabelText('Agrandir · Pirogues à Soumbédioune')).toBeTruthy();
  expect(screen.getAllByText('Wikimédia Commons · Ibou SENE · CC BY-SA 4.0').length).toBe(2);
  expect(global.fetch).not.toHaveBeenCalled();
});
test('Sans photo vérifiée, la savane est montrée et annoncée comme une illustration',async()=>{
  global.fetch=jest.fn(async()=>({ok:true,json:async()=>({images:[]})}));
  const view=await render(<Gallery item={{key:'wanar',title:'Wanar',photo:'Wanar'}}/>);
  expect(await screen.findByLabelText('Illustration de savane avec des baobabs')).toBeTruthy();
  expect(screen.getByText(/^Illustration · Pas encore de photo vérifiée/)).toBeTruthy();
  expect(global.fetch).not.toHaveBeenCalled();
  await view.rerender(<Gallery item={{key:'marche-hlm',title:'Marché HLM',photo:'Marché HLM'}}/>);
  expect(await screen.findByLabelText('Illustration de savane avec des baobabs')).toBeTruthy();
  expect(global.fetch).toHaveBeenCalledTimes(1);
  expect(screen.getByText('Réessayer')).toBeTruthy();
});
test('Une panne n’est pas présentée comme une absence de photo',async()=>{
  global.fetch=jest.fn(async()=>({ok:false}));
  await render(<Gallery item={{key:'marche-hlm',title:'Marché HLM',photo:'Marché HLM'}}/>);
  expect(await screen.findByText(/Chargement impossible/)).toBeTruthy();
  expect(screen.queryByLabelText('Illustration de savane avec des baobabs')).toBeNull();
});
