import React from 'react';
import {AppState} from 'react-native';
import {act,fireEvent,render,screen,waitFor} from '@testing-library/react-native';
import MediaTools from '../../src/MediaTools';
import Discussion from '../../src/Discussion';

jest.mock('expo-audio',()=>{
  const recorder={uri:'file:///micro.m4a',prepareToRecordAsync:jest.fn(async()=>{}),
    record:jest.fn(),stop:jest.fn(async()=>{})};
  let current=recorder;
  return {useAudioRecorder:()=>current,RecordingPresets:{HIGH_QUALITY:{}},
    requestRecordingPermissionsAsync:jest.fn(async()=>({granted:true})),
    setAudioModeAsync:jest.fn(async()=>{}),__recorder:recorder,__setRecorder:value=>{current=value;}};
});
jest.mock('expo-document-picker',()=>({getDocumentAsync:jest.fn()}));
jest.mock('expo-image-picker',()=>({launchImageLibraryAsync:jest.fn()}));
jest.mock('expo-image-manipulator',()=>({ImageManipulator:{},SaveFormat:{JPEG:'jpeg'}}));
jest.mock('expo-file-system',()=>({File:class{constructor(uri){this.uri=uri;this.size=4;}delete(){}},Paths:{cache:{uri:'file:///cache'}}}));
jest.mock('expo-speech',()=>({stop:jest.fn(async()=>{}),getAvailableVoicesAsync:jest.fn(async()=>[]),speak:jest.fn()}));
jest.mock('react-native-webview',()=>{
  const React=require('react');
  const {Pressable,Text}=require('react-native');
  return {WebView:jest.fn(({onMessage})=>React.createElement(Pressable,{
    testID:'chat-webview',onPress:()=>onMessage({nativeEvent:{
      url:'https://teranga-ai.fr/csrf',data:JSON.stringify({d:'Réponse de test',done:true})
    }})
  },React.createElement(Text,null,'Recevoir la réponse')))};
});
jest.mock('react-native-safe-area-context',()=>{
  const React=require('react');
  const {View}=require('react-native');
  return {SafeAreaView:props=>React.createElement(View,props)};
});
jest.mock('@expo/vector-icons/Ionicons',()=>{
  const React=require('react');
  const {Text}=require('react-native');
  return {__esModule:true,default:({name})=>React.createElement(Text,null,name)};
});
jest.mock('../../src/Documents.jsx',()=>()=>null);
jest.mock('../../src/Online',()=>({__esModule:true,default:()=>null,external:jest.fn()}));
jest.mock('../../src/Gallery',()=>()=>null);
jest.mock('../../src/PhotoViewer',()=>()=>null);

const audio=require('expo-audio');
let background;

beforeEach(()=>{
  jest.clearAllMocks();
  audio.__setRecorder(audio.__recorder);
  jest.spyOn(AppState,'addEventListener').mockImplementation((_,listener)=>{
    background=listener;
    return {remove(){}};
  });
});

afterEach(()=>jest.restoreAllMocks());

test('Saly : refus HTTP de la WebView, brouillon intact et nouvel envoi manuel',async()=>{
  const {WebView}=require('react-native-webview');
  const current=()=>WebView.mock.calls.at(-1)[0];
  const url='https://teranga-ai.fr/csrf';
  await render(<Discussion initial="Montre moi saly" submit profile="Voyageur" lang="fr" close={()=>{}}/>);
  await waitFor(()=>expect(current().injectedJavaScript).toContain('photos de Saly'));
  const first=current();
  expect(first.source.uri).toBe(url);
  expect(first.onShouldStartLoadWithRequest({url:'http://teranga-ai.fr/csrf'})).toBe(false);
  await act(async()=>first.onHttpError({nativeEvent:{url,statusCode:503}}));
  expect(screen.getByText(/Teranga.*indisponible.*503/)).toBeTruthy();
  expect(screen.getByLabelText('Ta question').props.value).toBe('Montre moi saly');
  expect(screen.queryByTestId('chat-webview')).toBeNull();
  await fireEvent.press(screen.getByText('Consulter la fiche de Saly'));
  await fireEvent.press(screen.getByText('Retour à la discussion'));
  await fireEvent.press(screen.getByLabelText('Envoyer'));
  await act(async()=>first.onError({nativeEvent:{url}}));
  await act(async()=>current().onMessage({nativeEvent:{url,data:JSON.stringify({
    done:true,img:{url:'https://upload.wikimedia.org/saly.jpg',credit:'Photo de test'}
  })}}));
  expect(screen.getByText('Photo de test')).toBeTruthy();
});

test('Le chat affiche les photos successives, puis complète la bonne galerie sans effacer la saisie',async()=>{
  const {WebView}=require('react-native-webview');
  const current=()=>WebView.mock.calls.at(-1)[0];
  const deliver=event=>act(async()=>current().onMessage({nativeEvent:{
    url:'https://teranga-ai.fr/csrf',data:JSON.stringify(event)
  }}));
  const image=n=>({url:'https://upload.wikimedia.org/saly'+n+'.jpg',alt:'Saly '+n,credit:'Crédit '+n});
  await render(<Discussion initial="Montre-moi Saly" submit profile="Voyageur" lang="fr" close={()=>{}}/>);
  await waitFor(()=>expect(current().injectedJavaScript).toContain('photos de Saly'));
  await deliver({d:'Saly'});
  await deliver({img:image(1)});
  await deliver({img:[image(1),image(2)],done:true});
  expect(screen.getByText('Crédit 1')).toBeTruthy();
  expect(screen.getByText('Crédit 2')).toBeTruthy();
  await fireEvent.changeText(screen.getByLabelText('Ta question'),'Mon brouillon');
  await fireEvent.press(screen.getByText('Plus de photos'));
  expect(current().injectedJavaScript).toContain('Plus de photos');
  expect(current().injectedJavaScript).toContain('photos de Saly');
  await deliver({img:[image(2),image(3)],done:true});
  expect(screen.getAllByText('Crédit 2')).toHaveLength(1);
  expect(screen.getByText('Crédit 3')).toBeTruthy();
  expect(screen.getByLabelText('Ta question').props.value).toBe('Mon brouillon');
  await fireEvent.press(screen.getByText('Plus de photos'));
  await deliver({error:503});
  expect(screen.getByText('Crédit 3')).toBeTruthy();
  await fireEvent.press(screen.getByText('Réessayer'));
  await deliver({img:image(3),done:true});
  expect(screen.getByText('Aucune autre photo disponible.')).toBeTruthy();
  expect(screen.queryByText('Plus de photos')).toBeNull();
});

test('La relance montre les plages du dernier lieu et écarte les photos de la ville précédente',async()=>{
  const {WebView}=require('react-native-webview');
  const saved=['Dakar','Saly'].flatMap(place=>[{role:'user',content:'Montre-moi '+place},{role:'assistant',content:place}]);
  await render(<Discussion initial="Et ses plages ?" submit saved={saved} profile="Voyageur" lang="fr" close={()=>{}}/>);
  const current=()=>WebView.mock.calls.at(-1)[0];
  await waitFor(()=>expect(current().injectedJavaScript).toContain('plages de Saly'));
  const img=['Dakar','Saly'].map(city=>({url:'https://upload.wikimedia.org/'+city+'.jpg',
    alt:'Plage de '+city,search_query:city+' plage',credit:'Auteur '+city}));
  await act(async()=>current().onMessage({nativeEvent:{url:'https://teranga-ai.fr/csrf',data:JSON.stringify({img,done:true})}}));
  expect(screen.getByText('Auteur Saly')).toBeTruthy();
  expect(screen.queryByText('Auteur Dakar')).toBeNull();
  expect(screen.getByText('Et ses plages ?')).toBeTruthy();
});

test('Le micro utilise le nouvel enregistreur après un rendu puis s’arrête en arrière-plan',async()=>{
  const warnings=[];
  jest.spyOn(console,'error').mockImplementation((...args)=>warnings.push(args.join(' ')));
  const view=await render(<MediaTools mode="mic" close={()=>{}} attach={()=>{}} transcribe={()=>{}}/>);
  const recorderApresRendu={uri:'file:///micro-nouveau.m4a',prepareToRecordAsync:jest.fn(async()=>{}),
    record:jest.fn(),stop:jest.fn(async()=>{})};
  audio.__setRecorder(recorderApresRendu);
  await view.rerender(<MediaTools mode="mic" close={()=>{}} attach={()=>{}} transcribe={()=>{}}/>);

  await fireEvent.press(view.getByText('Démarrer le micro'));
  await waitFor(()=>expect(view.getByText('● Arrêter et transcrire')).toBeTruthy());
  expect(recorderApresRendu.record).toHaveBeenCalledTimes(1);
  expect(audio.__recorder.record).not.toHaveBeenCalled();
  await act(async()=>background('background'));

  await waitFor(()=>expect(recorderApresRendu.stop).toHaveBeenCalledTimes(1));
  expect(audio.__recorder.stop).not.toHaveBeenCalled();
  expect(audio.setAudioModeAsync).toHaveBeenLastCalledWith({allowsRecording:false});
  expect(warnings).toEqual([]);
});

test('La question validée à l’accueil reste active en mode Strict après le montage',async()=>{
  const warnings=[];
  jest.spyOn(console,'error').mockImplementation((...args)=>warnings.push(args.join(' ')));
  jest.spyOn(console,'warn').mockImplementation((...args)=>warnings.push(args.join(' ')));
  const props={initial:'Question test',submit:true,profile:'Voyageur',lang:'fr',close:()=>{}};
  const screenView=await render(<React.StrictMode><Discussion {...props}/></React.StrictMode>);

  await waitFor(()=>expect(require('react-native-webview').WebView).toHaveBeenCalled());
  await screenView.rerender(<React.StrictMode><Discussion {...props}/></React.StrictMode>);
  const {onMessage}=require('react-native-webview').WebView.mock.calls.at(-1)[0];
  await act(async()=>onMessage({nativeEvent:{url:'https://teranga-ai.fr/csrf',data:JSON.stringify({d:'Réponse de test',done:true})}}));

  expect(await screen.findByText('Réponse de test')).toBeTruthy();
  expect(warnings).toEqual([]);
});
