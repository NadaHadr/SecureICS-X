# Generated from grammars/StructuredText.g4 by ANTLR 4.13.0
from antlr4 import *
if "." in __name__:
    from .StructuredTextParser import StructuredTextParser
else:
    from StructuredTextParser import StructuredTextParser

# This class defines a complete generic visitor for a parse tree produced by StructuredTextParser.

class StructuredTextVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by StructuredTextParser#compilationUnit.
    def visitCompilationUnit(self, ctx:StructuredTextParser.CompilationUnitContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#configDecl.
    def visitConfigDecl(self, ctx:StructuredTextParser.ConfigDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#resourceDecl.
    def visitResourceDecl(self, ctx:StructuredTextParser.ResourceDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#taskDecl.
    def visitTaskDecl(self, ctx:StructuredTextParser.TaskDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#progAssign.
    def visitProgAssign(self, ctx:StructuredTextParser.ProgAssignContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#typeSection.
    def visitTypeSection(self, ctx:StructuredTextParser.TypeSectionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#typeDecl.
    def visitTypeDecl(self, ctx:StructuredTextParser.TypeDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#enumType.
    def visitEnumType(self, ctx:StructuredTextParser.EnumTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#subrangeType.
    def visitSubrangeType(self, ctx:StructuredTextParser.SubrangeTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#aliasType.
    def visitAliasType(self, ctx:StructuredTextParser.AliasTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#pouDecl.
    def visitPouDecl(self, ctx:StructuredTextParser.PouDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#programDecl.
    def visitProgramDecl(self, ctx:StructuredTextParser.ProgramDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#functionBlockDecl.
    def visitFunctionBlockDecl(self, ctx:StructuredTextParser.FunctionBlockDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#functionDecl.
    def visitFunctionDecl(self, ctx:StructuredTextParser.FunctionDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#globalVarBlock.
    def visitGlobalVarBlock(self, ctx:StructuredTextParser.GlobalVarBlockContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#varBlock.
    def visitVarBlock(self, ctx:StructuredTextParser.VarBlockContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#varHead.
    def visitVarHead(self, ctx:StructuredTextParser.VarHeadContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#varDecl.
    def visitVarDecl(self, ctx:StructuredTextParser.VarDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#varDeclItem.
    def visitVarDeclItem(self, ctx:StructuredTextParser.VarDeclItemContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#dataType.
    def visitDataType(self, ctx:StructuredTextParser.DataTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#simpleType.
    def visitSimpleType(self, ctx:StructuredTextParser.SimpleTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#bitStringType.
    def visitBitStringType(self, ctx:StructuredTextParser.BitStringTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#arrayType.
    def visitArrayType(self, ctx:StructuredTextParser.ArrayTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#subrange.
    def visitSubrange(self, ctx:StructuredTextParser.SubrangeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#structType.
    def visitStructType(self, ctx:StructuredTextParser.StructTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#structElem.
    def visitStructElem(self, ctx:StructuredTextParser.StructElemContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#stringType.
    def visitStringType(self, ctx:StructuredTextParser.StringTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#stmtList.
    def visitStmtList(self, ctx:StructuredTextParser.StmtListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#statement.
    def visitStatement(self, ctx:StructuredTextParser.StatementContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#assignment.
    def visitAssignment(self, ctx:StructuredTextParser.AssignmentContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#lvalue.
    def visitLvalue(self, ctx:StructuredTextParser.LvalueContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#ifStmt.
    def visitIfStmt(self, ctx:StructuredTextParser.IfStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#caseStmt.
    def visitCaseStmt(self, ctx:StructuredTextParser.CaseStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#caseArm.
    def visitCaseArm(self, ctx:StructuredTextParser.CaseArmContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#caseConst.
    def visitCaseConst(self, ctx:StructuredTextParser.CaseConstContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#whileStmt.
    def visitWhileStmt(self, ctx:StructuredTextParser.WhileStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#repeatStmt.
    def visitRepeatStmt(self, ctx:StructuredTextParser.RepeatStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#forStmt.
    def visitForStmt(self, ctx:StructuredTextParser.ForStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#callStmt.
    def visitCallStmt(self, ctx:StructuredTextParser.CallStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#callArg.
    def visitCallArg(self, ctx:StructuredTextParser.CallArgContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#returnStmt.
    def visitReturnStmt(self, ctx:StructuredTextParser.ReturnStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#exitStmt.
    def visitExitStmt(self, ctx:StructuredTextParser.ExitStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#continueStmt.
    def visitContinueStmt(self, ctx:StructuredTextParser.ContinueStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#expr.
    def visitExpr(self, ctx:StructuredTextParser.ExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#unary.
    def visitUnary(self, ctx:StructuredTextParser.UnaryContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#literal.
    def visitLiteral(self, ctx:StructuredTextParser.LiteralContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#timeLiteral.
    def visitTimeLiteral(self, ctx:StructuredTextParser.TimeLiteralContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by StructuredTextParser#timeFrag.
    def visitTimeFrag(self, ctx:StructuredTextParser.TimeFragContext):
        return self.visitChildren(ctx)



del StructuredTextParser