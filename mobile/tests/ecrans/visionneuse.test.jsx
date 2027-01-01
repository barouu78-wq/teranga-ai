import React from 'react';
import {act,fireEvent,render,waitFor} from '@testing-library/react-native';
import PhotoViewer from '../../src/PhotoViewer.jsx';
import * as Sharing from 'expo-sharing';
import {File} from 'expo-file-system';

jest.mock('expo-image',()=>{
  const React=require('react');
  const {View}=require('react-native');
  return {Image:props=>React.createElement(View,{...props,testID:'viewer-image'})};
});
jest.mock('expo-file-system',()=>({
  Paths:{cache:{uri:'file:///cache/'}},
  File:class{static downloadFileAsync=jest.fn(async(_,file)=>file);static last=null;constructor(root,name){this.uri=root.uri+name;this.exists=true;this.delete=jest.fn();this.constructor.last=this;}}
}));
jest.mock('expo-sharing',()=>({isAvailableAsync:jest.fn(async()=>true),shareAsync:jest.fn(async()=>{})}));
jest.mock('react-native-safe-area-context',()=>{
  const React=require('react');const {View}=require('react-native');
  return {SafeAreaView:props=>React.createElement(View,props)};
});
jest.mock('../../src/Online',()=>({external:jest.fn()}));

const images=[
  {uri:'https://teranga-ai.fr/image-proxy?url=https%3A%2F%2Fcommons.wikimedia.org%2Fone',label:'Dakar',credit:'Auteur · CC BY',page:'https://commons.wikimedia.org/wiki/File:Dakar.jpg'},
  {uri:'https://teranga-ai.fr/image-proxy?url=https%3A%2F%2Fcommons.wikimedia.org%2Ftwo',label:'Saly',credit:'Autrice · CC BY'}
];
beforeEach(()=>jest.clearAllMocks());
afterEach(()=>jest.restoreAllMocks());

test('La visionneuse est plein écran, accessible et parcourt les photos',async()=>{
  const close=jest.fn();
  const view=await render(<PhotoViewer images={images} index={0} lang="fr" onClose={close}/>);
  expect(view.getByText('1 / 2')).toBeTruthy();
  expect(view.getByText('Auteur · CC BY')).toBeTruthy();
  expect(view.getByRole('button',{name:'Photo précédente'}).props.accessibilityState.disabled).toBe(true);
  await fireEvent.press(view.getByRole('button',{name:'Photo suivante'}));
  expect(view.getByText('2 / 2')).toBeTruthy();
  await fireEvent(view.getByTestId('photo-carousel'),'momentumScrollEnd',{nativeEvent:{contentOffset:{x:0,y:0}}});
  expect(view.getByText('1 / 2')).toBeTruthy();
  await fireEvent.press(view.getByRole('button',{name:'Photo suivante'}));
  expect(view.getByText('Autrice · CC BY')).toBeTruthy();
  await fireEvent.press(view.getByRole('button',{name:'Fermer'}));
  expect(close).toHaveBeenCalledTimes(1);
});

test('Le chargement, l’erreur et la reprise sont annoncés',async()=>{
  const view=await render(<PhotoViewer images={images} index={0} lang="en" onClose={()=>{}}/>);
  expect(view.getByText('Loading photo…')).toBeTruthy();
  await fireEvent(view.getAllByTestId('viewer-image')[0],'error');
  expect(view.getByText('Photo unavailable.')).toBeTruthy();
  await fireEvent.press(view.getByRole('button',{name:'Try again'}));
  expect(view.getByText('Loading photo…')).toBeTruthy();
});

test('Le geste à deux doigts est capturé pour zoomer et la source ouvre son lien',async()=>{
  const {external}=require('../../src/Online');
  const view=await render(<PhotoViewer images={images} index={0} lang="wo" onClose={()=>{}}/>);
  const surface=view.getAllByTestId('photo-zoom-surface')[0];
  expect(surface.props.onStartShouldSetResponder({nativeEvent:{touches:[{},{}]}})).toBe(true);
  await act(async()=>{
    const makeEvent=(touches,time,previous)=>({nativeEvent:{touches},touchHistory:{
      mostRecentTimeStamp:time,numberActiveTouches:2,indexOfSingleActiveTouch:-1,
      touchBank:touches.map(({pageX,pageY},i)=>({touchActive:true,currentTimeStamp:time,previousTimeStamp:previous,
        currentPageX:pageX,currentPageY:pageY,previousPageX:i?100:0,previousPageY:20}))
    }});
    surface.props.onResponderGrant(makeEvent([{pageX:0,pageY:20},{pageX:100,pageY:20}],1,1));
    surface.props.onResponderMove(makeEvent([{pageX:0,pageY:20},{pageX:200,pageY:20}],2,1));
  });
  expect(view.getByRole('button',{name:'Delloo yaatal bi'})).toBeTruthy();
  await fireEvent.press(view.getByRole('button',{name:'Delloo yaatal bi'}));
  expect(view.queryByRole('button',{name:'Delloo yaatal bi'})).toBeNull();
  expect(view.getByRole('button',{name:'Gongikuwaay ak sañ-sañ'})).toBeTruthy();
  await fireEvent.press(view.getByRole('button',{name:'Gongikuwaay ak sañ-sañ'}));
  expect(external).toHaveBeenCalledWith(images[0].page);
});

test('Le partage télécharge la vraie photo dans le cache puis supprime le temporaire',async()=>{
  const close=jest.fn();
  const view=await render(<PhotoViewer images={images} index={0} lang="fr" onClose={close}/>);
  await fireEvent.press(view.getByRole('button',{name:'Partager la photo'}));
  await waitFor(()=>expect(Sharing.shareAsync).toHaveBeenCalledWith(
    expect.stringMatching(/^file:\/\/\/cache\/teranga-photo-\d+\.jpg$/),expect.objectContaining({mimeType:'image/jpeg'})
  ));
  expect(File.downloadFileAsync).toHaveBeenCalledWith(images[0].uri,expect.any(File),{idempotent:true});
  expect(File.last.delete).toHaveBeenCalledTimes(1);
});

test('Le partage conserve le format PNG de la photo',async()=>{
  const png={...images[0],uri:'https://teranga-ai.fr/image-proxy?url=https%3A%2F%2Fcommons.wikimedia.org%2Fphoto.png'};
  const view=await render(<PhotoViewer images={[png]} index={0} lang="en" onClose={()=>{}}/>);
  await fireEvent.press(view.getByRole('button',{name:'Share photo'}));
  await waitFor(()=>expect(Sharing.shareAsync).toHaveBeenCalledWith(
    expect.stringMatching(/\.png$/),expect.objectContaining({mimeType:'image/png',UTI:'public.png'})
  ));
});

test('Une URL non servie par le relais ne charge et ne partage pas un autre domaine',async()=>{
  const image={...images[0],uri:'https://example.com/photo.jpg'};
  const view=await render(<PhotoViewer images={[image]} index={0} onClose={()=>{}}/>);
  expect(view.getByText('Photo indisponible.')).toBeTruthy();
  expect(view.getByRole('button',{name:'Partager la photo'}).props.accessibilityState.disabled).toBe(true);
});
