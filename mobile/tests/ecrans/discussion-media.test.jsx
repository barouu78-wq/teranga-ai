import React from 'react';
import {Alert,AppState} from 'react-native';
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
  expect(screen.queryByTestId('chat-webview',{includeHiddenElements:true})).toBeNull();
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

const csrf='https://teranga-ai.fr/csrf';
const view=()=>require('react-native-webview').WebView.mock.calls.at(-1)[0];
const answer=event=>act(async()=>view().onMessage({nativeEvent:{url:csrf,data:JSON.stringify(event)}}));

test('Une coupure garde à l’écran le texte déjà reçu, jusqu’au prochain envoi',async()=>{
  const remember=jest.fn();
  await render(<Discussion initial="Parle-moi du TER" submit remember={remember} profile="Voyageur" lang="fr" close={()=>{}}/>);
  await waitFor(()=>expect(view().injectedJavaScript).toContain('TER'));
  await answer({d:'Le TER relie Dakar'});
  await act(async()=>view().onError({nativeEvent:{url:csrf}}));
  expect(screen.getByText('Le TER relie Dakar')).toBeTruthy();
  expect(screen.getByText('Réponse incomplète')).toBeTruthy();
  expect(screen.getByText(/Connexion interrompue/)).toBeTruthy();
  expect(screen.getByLabelText('Ta question').props.value).toBe('Parle-moi du TER');
  expect(remember).not.toHaveBeenCalled();
  await fireEvent.press(screen.getByLabelText('Envoyer'));
  expect(screen.queryByText('Le TER relie Dakar')).toBeNull();
  expect(view().injectedJavaScript).not.toContain('Le TER relie Dakar');
  await answer({d:'Le TER relie Dakar à Diamniadio.',done:true});
  expect(screen.queryByText('Réponse incomplète')).toBeNull();
});

test('Toucher la zone de saisie ouvre la connexion une seule fois, sans rien envoyer',async()=>{
  const {WebView}=require('react-native-webview');
  await render(<Discussion initial="" profile="Voyageur" lang="fr" close={()=>{}}/>);
  expect(WebView).not.toHaveBeenCalled();
  const input=screen.getByLabelText('Ta question');
  await act(async()=>input.props.onFocus());
  expect(screen.getAllByTestId('chat-webview',{includeHiddenElements:true})).toHaveLength(1);
  expect(view().source.uri).toBe(csrf);
  expect(view().injectedJavaScript).toBeUndefined();
  await act(async()=>screen.getByLabelText('Ta question').props.onFocus());
  expect(screen.getAllByTestId('chat-webview',{includeHiddenElements:true})).toHaveLength(1);
  // Sans réseau, rien n’est annoncé avant l’envoi.
  await act(async()=>view().onError({nativeEvent:{url:csrf}}));
  expect(screen.queryByRole('alert')).toBeNull();
  await fireEvent.changeText(screen.getByLabelText('Ta question'),'Parle-moi du TER');
  await fireEvent.press(screen.getByLabelText('Envoyer'));
  expect(view().injectedJavaScript).toContain('TER');
});

test('L’attente dit ce que fait Teranga : recherche web ou photos',async()=>{
  await render(<Discussion initial="Prix du TER ?" submit profile="Voyageur" lang="fr" close={()=>{}}/>);
  await waitFor(()=>expect(view().injectedJavaScript).toContain('TER'));
  expect(screen.getByText('Teranga prépare ta réponse…')).toBeTruthy();
  await answer({st:'web'});
  await answer({st:'wait'});
  expect(screen.getByText('Je cherche des informations à jour…')).toBeTruthy();
  await answer({d:'Le billet coûte…',done:true});
  await fireEvent.changeText(screen.getByLabelText('Ta question'),'Montre-moi Saly');
  await fireEvent.press(screen.getByLabelText('Envoyer'));
  expect(screen.getByText('Je cherche les photos…')).toBeTruthy();
});

test('Un flux rapide regroupe l’affichage sans perdre de texte',async()=>{
  await render(<Discussion initial="Parle-moi du TER" submit profile="Voyageur" lang="fr" close={()=>{}}/>);
  await waitFor(()=>expect(view().injectedJavaScript).toContain('TER'));
  await act(async()=>{
    for(const d of ['Le ','TER ','relie ','Dakar.'])view().onMessage({nativeEvent:{url:csrf,data:JSON.stringify({d})}});
  });
  expect(await screen.findByText('Le TER relie Dakar.')).toBeTruthy();
});

test('L’aperçu charge la vignette, puis la photo entière si la vignette manque',async()=>{
  const {default:ChatPhotos}=require('../../src/ChatPhotos');
  const base='https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Saly.jpg/';
  const pictures=require('../../src/chat').photos({url:base+'1280px-Saly.jpg',alt:'Saly',credit:'Auteur'});
  await render(<ChatPhotos item={{pictures}} lang="fr" profile="Voyageur"/>);
  const image=()=>screen.getByLabelText('Agrandir · Saly').children[0];
  expect(image().props.source.uri).toContain('500px-Saly');
  await act(async()=>image().props.onError());
  expect(image().props.source.uri).toContain('1280px-Saly');
  await act(async()=>image().props.onError());
  expect(screen.getByText(/Chargement impossible/)).toBeTruthy();
});

test('Une réponse se signale après confirmation, une seule fois',async()=>{
  const alert=jest.spyOn(Alert,'alert').mockImplementation(()=>{});
  const saved=[{role:'user',content:'Où est Gorée ?'},{role:'assistant',content:'À Paris.'}];
  await render(<Discussion initial="" saved={saved} profile="Voyageur" lang="fr" close={()=>{}}/>);
  await fireEvent.press(screen.getByText('Signaler cette réponse'));
  expect(screen.queryByTestId('chat-webview',{includeHiddenElements:true})).toBeNull();
  expect(alert.mock.calls[0][1]).toMatch(/question et cette réponse/);
  await act(async()=>alert.mock.calls[0][2].find(b=>b.text==='Elle est fausse').onPress());
  expect(view().injectedJavaScript).toContain('/api/report');
  expect(view().injectedJavaScript).toContain('wrong');
  await act(async()=>view().onHttpError({nativeEvent:{url:csrf,statusCode:503}}));
  expect(alert.mock.calls[1][0]).toBe('Signalement non envoyé');
  await fireEvent.press(screen.getByText('Signaler cette réponse'));
  await act(async()=>alert.mock.calls[2][2].find(b=>b.text==='Elle est choquante').onPress());
  await answer({ok:true});
  expect(alert.mock.calls[3][0]).toBe('Signalement envoyé');
  expect(screen.queryByText('Signaler cette réponse')).toBeNull();
  expect(screen.getByText('Réponse signalée')).toBeTruthy();
});

test('Répondre « Dakar » à une question de l’IA envoie « Dakar », pas une demande de photos',async()=>{
  const saved=[{role:'user',content:'Trouve-moi un hôtel'},{role:'assistant',content:'Dans quelle ville ?'}];
  await render(<Discussion initial="Dakar" submit saved={saved} profile="Voyageur" lang="fr" close={()=>{}}/>);
  await waitFor(()=>expect(view().injectedJavaScript).toContain('Dans quelle ville ?'));
  expect(view().injectedJavaScript).not.toContain('photos de');
});
