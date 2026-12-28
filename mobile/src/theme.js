const React=require('react');
const {day,night}=require('./palette');
const Theme=React.createContext(day);
function themed(make){
  const styles=new Map();
  return function useTheme(){
    const colors=React.useContext(Theme);
    if(!styles.has(colors))styles.set(colors,make(colors));
    return {...colors,s:styles.get(colors)};
  };
}
module.exports={Theme,themed,day,night};
