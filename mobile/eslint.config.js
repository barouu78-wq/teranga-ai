const expo=require('eslint-config-expo/flat');
module.exports=[
  {ignores:['dist/**','.expo/**']},
  ...expo,
  // Les fonctions button() et field() du projet reçoivent des gestionnaires : ces règles du compilateur React
  // les prennent pour des lectures pendant le rendu. Les imports suivent volontairement des require.
  {rules:{'react-hooks/refs':'off','react-hooks/immutability':'off','react-hooks/set-state-in-effect':'off','import/first':'off'}},
  {files:['*.cjs','*.js','tests/**'],languageOptions:{globals:require('globals').node}},
  {files:['tests/ecrans/**'],languageOptions:{globals:require('globals').jest}}
];
