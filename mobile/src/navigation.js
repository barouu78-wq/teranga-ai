function scrollToTop(view) {
  if (view?.scrollToOffset) view.scrollToOffset({offset:0,animated:true});
  else view?.scrollTo({y:0,animated:true});
}

module.exports={scrollToTop};
