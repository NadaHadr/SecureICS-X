grammar StructuredText;

// ======= ENTRY =======
compilationUnit
  : (configDecl | typeSection | pouDecl | globalVarBlock | ';')* EOF
  ;

// ======= CONFIG / RESOURCE / TASK =======
configDecl
  : 'CONFIGURATION' ID
      (resourceDecl)+
    'END_CONFIGURATION'
  ;

resourceDecl
  : 'RESOURCE' ID 'ON' ID
      (taskDecl | progAssign)*
    'END_RESOURCE'
  ;

taskDecl
  : 'TASK' ID '(' 'INTERVAL' ':=' timeLiteral (',' 'PRIORITY' ':=' INT)? ')'';'
  ;

progAssign
  : 'PROGRAM' ID 'OF' ID ';'
    ('ON' ID '(' ID ')'';')?      // ON Task(ProgramInst);
  ;

// ======= TYPES =======
typeSection
  : 'TYPE' typeDecl+ 'END_TYPE'
  ;

typeDecl
  : ID ':' (dataType | enumType | subrangeType | aliasType) ';'
  ;

enumType
  : '(' ID (',' ID)* ')'
  ;

subrangeType
  : 'RANGE' '(' INT '..' INT ')'
  ;

aliasType
  : 'ALIAS' dataType
  ;

// ======= POUs =======
pouDecl
  : programDecl
  | functionBlockDecl
  | functionDecl
  ;

programDecl
  : 'PROGRAM' ID varBlock* stmtList 'END_PROGRAM'
  ;

functionBlockDecl
  : 'FUNCTION_BLOCK' ID varBlock* stmtList 'END_FUNCTION_BLOCK'
  ;

functionDecl
  : 'FUNCTION' ID ':' dataType varBlock* stmtList 'END_FUNCTION'
  ;

// ======= VARS =======
globalVarBlock   : 'VAR_GLOBAL' varDecl+ 'END_VAR' ;
varBlock         : varHead varDecl+ 'END_VAR' ;
varHead
  : 'VAR' | 'VAR_INPUT' | 'VAR_OUTPUT' | 'VAR_IN_OUT' | 'VAR_TEMP' | 'VAR_EXTERNAL' | 'VAR_CONSTANT'
  ;

varDecl
  : varDeclItem (';' varDeclItem)* ';'?
  ;

varDeclItem
  : ID (AT DIRECT_ADDRESS)? ':' dataType (':=' expr)?
  ;

// ======= DATA TYPES =======
dataType
  : simpleType
  | bitStringType
  | arrayType
  | structType
  | stringType
  | ID                    // user-defined type
  ;

simpleType
  : 'BOOL' | 'SINT' | 'INT' | 'DINT' | 'LINT'
  | 'USINT'| 'UINT'| 'UDINT'| 'ULINT'
  | 'REAL' | 'LREAL'
  | 'TIME' | 'DATE' | 'TOD' | 'DT'
  ;

bitStringType
  : 'BYTE' | 'WORD' | 'DWORD' | 'LWORD'
  ;

arrayType
  : 'ARRAY' '[' subrange (',' subrange)* ']' 'OF' dataType
  ;
subrange : INT '..' INT ;

structType
  : 'STRUCT' structElem+ 'END_STRUCT'
  ;
structElem
  : ID ':' dataType (':=' expr)? ';'
  ;

stringType
  : 'STRING' ('[' INT ']')?
  ;

// ======= STATEMENTS =======
stmtList    : statement+ ;
statement
  : assignment ';'
  | ifStmt
  | caseStmt
  | whileStmt
  | repeatStmt
  | forStmt
  | callStmt ';'
  | returnStmt ';'
  | exitStmt ';'
  | continueStmt ';'
  | ';'
  ;

assignment  : lvalue ':=' expr ;
lvalue      : ID ('.' ID | '[' expr (',' expr)* ']' )* ;

ifStmt
  : 'IF' expr 'THEN' stmtList ('ELSIF' expr 'THEN' stmtList)* ('ELSE' stmtList)? 'END_IF'
  ;

caseStmt
  : 'CASE' expr 'OF' caseArm+ ('ELSE' stmtList)? 'END_CASE'
  ;
caseArm
  : caseConst (',' caseConst)* ':' stmtList
  ;
caseConst
  : INT | BOOL | STRING | ID | timeLiteral
  ;

whileStmt  : 'WHILE' expr 'DO' stmtList 'END_WHILE' ;
repeatStmt : 'REPEAT' stmtList 'UNTIL' expr 'END_REPEAT' ;
forStmt    : 'FOR' ID ':=' expr 'TO' expr ('BY' expr)? 'DO' stmtList 'END_FOR' ;
callStmt   : ID '(' (callArg (',' callArg)*)? ')' ;
callArg    : (ID ':=')? expr ;
returnStmt : 'RETURN' ;
exitStmt   : 'EXIT' ;
continueStmt: 'CONTINUE' ;

// ======= EXPRESSIONS =======
expr
  : expr 'OR' expr
  | expr 'XOR' expr
  | expr 'AND' expr
  | 'NOT' expr
  | expr ('=' | '<>' | '<' | '>' | '<=' | '>=') expr
  | expr ('+' | '-') expr
  | expr ('*' | '/' | 'MOD') expr
  | expr ('SHL'|'SHR'|'ROL'|'ROR') expr
  | '(' expr ')'
  | unary
  ;

unary
  : '+' unary
  | '-' unary
  | literal
  | lvalue
  ;

literal
  : BOOL | INT | REAL | STRING | timeLiteral | BASED_INT
  ;

timeLiteral
  : 'T#' timeFrag ( '_' timeFrag )*
  ;
timeFrag
  : INT 'ms' | INT 's' | INT 'm' | INT 'h' | INT 'd'
  ;

BASED_INT       : BASE '#' HEX_DIGITS ;
fragment BASE    : '2' | '8' | '10' | '16' ;
fragment HEX_DIGITS : [0-9A-Fa-f_]+ ;

// ======= TOKENS =======
AT              : 'AT' ;  
BOOL            : 'TRUE' | 'FALSE' ;
DIRECT_ADDRESS  : '%' [IQM][A-Za-z0-9_.]* ;
ID              : [A-Za-z_][A-Za-z0-9_]* ;
INT             : [0-9]+ ;
REAL            : [0-9]+'.'[0-9]* | '.'[0-9]+ ;
STRING          : '\'' (~['\r\n] | '\'\'' )* '\'' ;
WS              : [ \t\r\n\f]+ -> skip ;
COMMENT         : '(*' .*? '*)' -> skip ;
LINE_COMMENT    : '//' ~[\r\n]* -> skip ;
PRAGMA          : '{'~[}]*'}'   -> skip ;
