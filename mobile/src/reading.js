function sections(text) {
  return text.split(/^([ \t]*(?:(?:jours?|days?)[ \t]+\d{1,3}(?:[ \t]*(?:[-–—à]|to)[ \t]*\d{1,3})?|budget|total|transport|hébergement|repas)[ \t]*[:–—-])/gim);
}

function anchor(pending,id,y) {
  if (!id || pending.current!==id) return;
  pending.current=null;
  return Math.max(0,y-12);
}

module.exports={sections,anchor};
