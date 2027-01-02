import React,{useEffect,useMemo,useRef,useState} from 'react';
import {ActivityIndicator,Dimensions,Modal,PanResponder,Platform,Pressable,ScrollView,Text,View} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {Image} from 'expo-image';
import {File,Paths} from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import {external} from './Online';
const {themed}=require('./theme');
const useTheme=themed(()=>({}));

const labels={
  fr:{close:'Fermer',previous:'Photo précédente',next:'Photo suivante',share:'Partager la photo',source:'Source et licence',loading:'Chargement de la photo…',failed:'Photo indisponible.',retry:'Réessayer',zoom:'Zoomer avec deux doigts',reset:'Réinitialiser le zoom',unavailable:'Partage indisponible.'},
  en:{close:'Close',previous:'Previous photo',next:'Next photo',share:'Share photo',source:'Source and licence',loading:'Loading photo…',failed:'Photo unavailable.',retry:'Try again',zoom:'Pinch to zoom',reset:'Reset zoom',unavailable:'Sharing unavailable.'},
  wo:{close:'Tëj',previous:'Nataal bi weesu',next:'Nataal bi ci topp',share:'Séddoo nataal bi',source:'Gongikuwaay ak sañ-sañ',loading:'Yebum nataal bi…',failed:'Nataal bi amul.',retry:'Jéemaat',zoom:'Tëq ak ñaari baaraam ngir yaatal',reset:'Delloo yaatal bi',unavailable:'Séddoo bi mëntuwul.'}
};
const photoURL=value=>typeof value==='string'&&value.startsWith('https://teranga-ai.fr/image-proxy?url=')?value:null;
function extension(uri){
  try{
    const path=new URL(uri).searchParams.get('url')||'';
    const match=/\.([a-z0-9]{2,5})$/i.exec(new URL(path).pathname);
    return ({jpeg:'jpg',jpg:'jpg',png:'png',webp:'webp',gif:'gif'})[match?.[1].toLowerCase()]||'jpg';
  }catch{return 'jpg';}
}
function mime(uri){return ({png:'image/png',webp:'image/webp',gif:'image/gif'})[extension(uri)]||'image/jpeg';}
function uti(uri){return ({png:'public.png',webp:'org.webmproject.webp',gif:'com.compuserve.gif'})[extension(uri)]||'public.jpeg';}
function remove(file){try{if(file?.exists)file.delete();}catch{}}
function Button({label,onPress,disabled=false}){
  return <Pressable accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress}
    style={({pressed})=>({minHeight:46,minWidth:46,justifyContent:'center',alignItems:'center',paddingHorizontal:12,borderRadius:14,opacity:disabled?0.35:pressed?0.65:1})}>
    <Text style={{color:'white',fontWeight:'700',fontSize:15}}>{label}</Text>
  </Pressable>;
}

function ZoomImage({uri,thumb,label,onError,onLoad,resetLabel}){
  const [zoom,setZoom]=useState({scale:1,x:0,y:0});
  const current=useRef(zoom);
  current.current=zoom;
  const base=useRef({scale:1,x:0,y:0,distance:0,mx:0,my:0});
  const distance=touches=>{
    if(touches.length<2)return 0;
    const dx=touches[0].pageX-touches[1].pageX,dy=touches[0].pageY-touches[1].pageY;
    return Math.hypot(dx,dy);
  };
  const pan=useMemo(()=>PanResponder.create({
    onStartShouldSetPanResponder:e=>e.nativeEvent.touches.length>1,
    onMoveShouldSetPanResponder:e=>e.nativeEvent.touches.length>1||current.current.scale>1,
    onPanResponderGrant:e=>{
      const touches=e.nativeEvent.touches;
      base.current={...current.current,distance:distance(touches),mx:touches.length>1?(touches[0].pageX+touches[1].pageX)/2:touches[0]?.pageX||0,my:touches.length>1?(touches[0].pageY+touches[1].pageY)/2:touches[0]?.pageY||0};
    },
    onPanResponderMove:e=>{
      const touches=e.nativeEvent.touches;
      if(touches.length>1){
        const d=distance(touches);
        if(!base.current.distance)base.current={...current.current,distance:d,mx:(touches[0].pageX+touches[1].pageX)/2,my:(touches[0].pageY+touches[1].pageY)/2};
        const scale=Math.max(1,Math.min(5,base.current.scale*d/(base.current.distance||d)));
        const next={scale,x:scale===1?0:base.current.x,y:scale===1?0:base.current.y};current.current=next;setZoom(next);
      }else if(base.current.scale>1&&touches.length){
        const next={...current.current,x:base.current.x+touches[0].pageX-base.current.mx,y:base.current.y+touches[0].pageY-base.current.my};current.current=next;setZoom(next);
      }
    },
    onPanResponderRelease:()=>{base.current.distance=0;base.current.scale=current.current.scale;base.current.x=current.current.x;base.current.y=current.current.y;}
  }),[]);
  return <View style={{flex:1,justifyContent:'center',alignItems:'center',overflow:'hidden'}}>
    <View testID="photo-zoom-surface" style={{width:'100%',height:'100%',justifyContent:'center',alignItems:'center'}} {...pan.panHandlers}>
      <Image source={{uri}} placeholder={thumb?{uri:thumb}:undefined} placeholderContentFit="contain" accessible accessibilityLabel={label||'Photo'} contentFit="contain" cachePolicy="memory-disk"
        onError={onError} onLoad={onLoad} style={{width:'100%',height:'100%',transform:[{translateX:zoom.x},{translateY:zoom.y},{scale:zoom.scale}]}}/>
    </View>
    {zoom.scale>1&&<View style={{position:'absolute',bottom:8,right:8}}><Button label={resetLabel} onPress={()=>{const next={scale:1,x:0,y:0};current.current=next;base.current=next;setZoom(next);}}/></View>}
  </View>;
}

export default function PhotoViewer({images=[],index,onClose,lang='fr'}){
  const {accent}=useTheme();
  const text=labels[String(lang).toLowerCase().slice(0,2)]||labels.fr;
  const [position,setPosition]=useState(index??0);
  const [statuses,setStatuses]=useState({});
  const [attempts,setAttempts]=useState({});
  const [sharing,setSharing]=useState(false);
  const [shareError,setShareError]=useState(false);
  const carousel=useRef(null);
  const pageWidth=Dimensions.get('window').width;
  const photo=images[position];
  const uri=photoURL(photo?.uri);
  const status=statuses[photo?.uri]||'loading';
  const close=useRef(onClose);
  close.current=onClose;
  useEffect(()=>{
    if(index!==null&&index!==undefined){setPosition(Math.max(0,Math.min(index,images.length-1)));setShareError(false);}
  },[index,images]);
  useEffect(()=>{carousel.current?.scrollTo({x:position*pageWidth,animated:false});},[position,pageWidth]);
  async function share(){
    if(!uri||sharing)return;
    setSharing(true);setShareError(false);
    const file=new File(Paths.cache,`teranga-photo-${Date.now()}.${extension(uri)}`);
    let shared=false,downloaded=file;
    try{
      if(!await Sharing.isAvailableAsync())throw Error();
      downloaded=await File.downloadFileAsync(uri,file,{idempotent:true});
      await Sharing.shareAsync(downloaded.uri,{mimeType:mime(uri),UTI:uti(uri),dialogTitle:photo.credit||photo.label});
      shared=true;
    }catch{setShareError(true);}
    finally{
      if(shared&&Platform.OS==='android')setTimeout(()=>remove(downloaded),600000);
      else remove(downloaded);
      setSharing(false);
    }
  }
  if(index===null||index===undefined||!images.length)return null;
  const validIndex=Math.max(0,Math.min(position,images.length-1));
  return <Modal visible transparent={false} animationType="fade" onRequestClose={()=>close.current?.()}>
    <SafeAreaView style={{flex:1,backgroundColor:'#101010'}}>
      <View style={{minHeight:54,flexDirection:'row',alignItems:'center',justifyContent:'space-between',paddingHorizontal:8}}>
        <Button label={text.close} onPress={()=>close.current?.()}/>
        <Text accessibilityRole="text" style={{color:'white'}}>{validIndex+1} / {images.length}</Text>
        <Button label={text.share} onPress={share} disabled={sharing||!uri}/>
      </View>
      {!uri||status==='error'?<View style={{flex:1,alignItems:'center',justifyContent:'center',gap:12,padding:24}}>
        <Text accessibilityRole="alert" style={{color:'white',textAlign:'center'}}>{text.failed}</Text>
        {uri&&<Button label={text.retry} onPress={()=>{setStatuses(old=>({...old,[photo.uri]:'loading'}));setAttempts(old=>({...old,[photo.uri]:(old[photo.uri]||0)+1}));}}/>}
      </View>:<View style={{flex:1}}>
        <ScrollView testID="photo-carousel" ref={carousel} horizontal pagingEnabled showsHorizontalScrollIndicator={false}
          contentOffset={{x:validIndex*pageWidth,y:0}}
          onMomentumScrollEnd={({nativeEvent})=>setPosition(Math.max(0,Math.min(images.length-1,Math.round(nativeEvent.contentOffset.x/pageWidth))))}>
          {images.map((image,i)=>{
            const imageUri=photoURL(image?.uri);
            return <View key={image?.uri||String(i)} style={{width:pageWidth,height:'100%'}}>
              {!imageUri?<View style={{flex:1,justifyContent:'center',alignItems:'center'}}><Text style={{color:'white'}}>{text.failed}</Text></View>:
                <ZoomImage key={(image?.uri||i)+'-'+(attempts[image.uri]||0)} uri={imageUri} thumb={photoURL(image?.thumb)} label={image.label} resetLabel={text.reset}
                  onLoad={()=>setStatuses(old=>({...old,[image.uri]:'ready'}))}
                  onError={()=>setStatuses(old=>({...old,[image.uri]:'error'}))}/>}
              {i===validIndex&&status==='loading'&&<View pointerEvents="none" style={{position:'absolute',inset:0,alignItems:'center',justifyContent:'center'}}>
                <ActivityIndicator color={accent} accessibilityLabel={text.loading}/><Text style={{color:'white',marginTop:8}}>{text.loading}</Text>
              </View>}
            </View>;
          })}
        </ScrollView>
      </View>}
      <View style={{paddingHorizontal:12,paddingBottom:8,gap:4}}>
        {!!(photo.credit||photo.label)&&<Text accessibilityRole="text" style={{color:'white',textAlign:'center'}}>{photo.credit||photo.label}</Text>}
        {!!photo.page&&<Button label={text.source} onPress={()=>external(photo.page)}/>}
        {shareError&&<Text accessibilityRole="alert" style={{color:'white',textAlign:'center'}}>{text.unavailable}</Text>}
        <View style={{flexDirection:'row',justifyContent:'space-between'}}>
          <Button label={text.previous} disabled={validIndex===0} onPress={()=>setPosition(validIndex-1)}/>
          <Button label={text.next} disabled={validIndex>=images.length-1} onPress={()=>setPosition(validIndex+1)}/>
        </View>
      </View>
    </SafeAreaView>
  </Modal>;
}
