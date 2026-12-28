function scrollToTop(view,reduced=false) {
  if (view?.scrollToOffset) view.scrollToOffset({offset:0,animated:!reduced});
  else view?.scrollTo({y:0,animated:!reduced});
}

function tabMotion(reduced){
  return reduced===false?{duration:165,useNativeDriver:true,toValue:1}:null;
}
module.exports={scrollToTop,tabMotion};
