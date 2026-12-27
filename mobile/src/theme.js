const React=require('react');
const {day,night}=require('./palette');
const Theme=React.createContext(day);
function themed(make){
  const light=make(day),dark=make(night);
  return function useTheme(){
    const colors=React.useContext(Theme);
    return {...colors,s:colors===night?dark:light};
  };
}
module.exports={Theme,themed,day,night};
