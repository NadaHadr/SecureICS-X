from __future__ import annotations
from antlr4 import InputStream, CommonTokenStream

from build.grammars.StructuredTextLexer import StructuredTextLexer
from build.grammars.StructuredTextParser import StructuredTextParser

from .st_visitor import IRBuilder

def build_ir_from_st(text: str):
    input_stream = InputStream(text)
    lexer = StructuredTextLexer(input_stream)
    token_stream = CommonTokenStream(lexer)
    parser = StructuredTextParser(token_stream)

    # If your start rule differs, change here:
    tree = parser.program()

    visitor = IRBuilder()
    ir = visitor.visit(tree)
    return ir



# parser → IR + helpers //////////////////