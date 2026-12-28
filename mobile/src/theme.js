const React=require('react');
const {day,night}=require('./palette');
const ReducedMotion=React.createContext(true);
const Theme=React.createContext(day);
function themed(make){
  const styles=new Map();
  return function useTheme(){
    const colors=React.useContext(Theme);
    if(!styles.has(colors))styles.set(colors,make(colors));
    return {...colors,s:styles.get(colors)};
  };
}
module.exports={ReducedMotion,Theme,themed,day,night};
