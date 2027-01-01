import React from 'react';
import {Pressable,Text,View} from 'react-native';
import {night} from './palette';
const {tr}=require('./langue');

// Aucun message d’erreur brut, contenu de conversation ou fichier envoyé.
export default class Recovery extends React.Component {
  state={failed:false};
  static getDerivedStateFromError(){return {failed:true};}
  render(){
    if(!this.state.failed)return this.props.children;
    return <View style={{flex:1,justifyContent:'center',padding:28,gap:18,backgroundColor:night.paper}}>
      <Text style={{color:night.gold,fontWeight:'800',fontSize:18}}>Teranga AI</Text>
      <Text accessibilityRole="alert" style={{color:night.ink,fontSize:23,fontWeight:'700'}}>{tr('Cet écran n’a pas pu s’afficher.')}</Text>
      <Text style={{fontSize:16,lineHeight:24,color:night.muted}}>{tr('Les brouillons non enregistrés peuvent être perdus. Si le problème revient, ferme puis relance l’application.')}</Text>
      <Pressable accessibilityRole="button" onPress={()=>this.setState({failed:false})}
        style={{backgroundColor:night.gold,borderRadius:18,padding:16,alignItems:'center'}}>
        <Text style={{color:night.onGold,fontWeight:'700',fontSize:16}}>{tr('Revenir à l’accueil')}</Text>
      </Pressable>
    </View>;
  }
}
