const native=require('react-native');

// Compiler les composants chargés à la demande avant le délai du premier test, même sans cache Jest.
for(const name of ['ActivityIndicator','Image','Keyboard','Pressable','ScrollView','Text','TextInput','View']){
  void native[name];
}
