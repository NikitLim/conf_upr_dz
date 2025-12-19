#!/usr/bin/env python3
import re
import argparse
import xml.etree.ElementTree as ET
from xml.dom import minidom

# ==============================
# ЛЕКСЕР
# ==============================

TOKEN_SPEC = [
    ("COMMENT", r"%[^\n]*"),
    ("NUMBER", r"0[bB][01]+"),
    ("STRING", r"'[^']*'"),
    ("DEF", r"def\b"),
    ("TABLE", r"table\b"),
    ("LIST", r"\(list"),
    ("IDENT", r"[a-zA-Z][_a-zA-Z0-9]*"),
    ("LBRACE", r"\{"),
    ("RBRACE", r"\}"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("LBRACKET", r"\["),
    ("RBRACKET", r"\]"),
    ("ASSIGN", r":="),
    ("EQUAL", r"="),
    ("COMMA", r","),
    ("WS", r"\s+"),
]

TOKEN_REGEX = "|".join(f"(?P<{n}>{r})" for n, r in TOKEN_SPEC)

class Token:
    def __init__(self, typ, val):
        self.type = typ
        self.value = val

def tokenize(text):
    tokens = []
    for m in re.finditer(TOKEN_REGEX, text):
        kind = m.lastgroup
        value = m.group()
        if kind in ("WS", "COMMENT"):
            continue
        tokens.append(Token(kind, value))
    return tokens

# ==============================
# ПАРСЕР
# ==============================

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.constants = {}

    def current(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, typ):
        tok = self.current()
        if not tok or tok.type != typ:
            raise SyntaxError(f"Ожидался {typ}, получено {tok.type if tok else 'EOF'}")
        self.pos += 1
        return tok

    def parse(self):
        result = []
        while self.current():
            if self.current().type == "DEF":
                self.parse_const()
            else:
                result.append(self.parse_value())
        return result

    def parse_const(self):
        self.consume("DEF")
        name = self.consume("IDENT").value
        self.consume("ASSIGN")
        value = self.parse_value()
        self.constants[name] = value

    def parse_value(self):
        tok = self.current()
        if tok.type == "NUMBER":
            self.consume("NUMBER")
            return int(tok.value, 2)
        if tok.type == "STRING":
            self.consume("STRING")
            return tok.value.strip("'")
        if tok.type == "LBRACE":
            return self.parse_const_ref()
        if tok.type == "LIST":
            return self.parse_list()
        if tok.type == "TABLE":
            return self.parse_table()
        raise SyntaxError(f"Неожиданный токен {tok.type}")

    def parse_const_ref(self):
        self.consume("LBRACE")
        name = self.consume("IDENT").value
        self.consume("RBRACE")
        if name not in self.constants:
            raise NameError(f"Константа {name} не определена")
        return self.constants[name]

    def parse_list(self):
        self.consume("LIST")
        values = []
        while self.current().type != "RPAREN":
            values.append(self.parse_value())
        self.consume("RPAREN")
        return values

    def parse_table(self):
        self.consume("TABLE")
        self.consume("LPAREN")
        self.consume("LBRACKET")
        result = {}
        while self.current().type != "RBRACKET":
            key = self.consume("IDENT").value
            self.consume("EQUAL")
            value = self.parse_value()
            result[key] = value
            if self.current().type == "COMMA":
                self.consume("COMMA")
        self.consume("RBRACKET")
        self.consume("RPAREN")
        return result

# ==============================
# XML
# ==============================

def to_xml(value, parent):
    if isinstance(value, dict):
        for k, v in value.items():
            el = ET.SubElement(parent, k)
            to_xml(v, el)
    elif isinstance(value, list):
        for item in value:
            el = ET.SubElement(parent, "item")
            to_xml(item, el)
    else:
        parent.text = str(value)

def build_xml(data):
    root = ET.Element("config")
    for item in data:
        el = ET.SubElement(root, "value")
        to_xml(item, el)
    return root

# ==============================
# CLI
# ==============================

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", "--input", required=True)
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()

    with open(args.input, encoding="utf-8") as f:
        text = f.read()

    tokens = tokenize(text)
    data = Parser(tokens).parse()
    xml_root = build_xml(data)

    xml_str = minidom.parseString(
        ET.tostring(xml_root)
    ).toprettyxml(indent="  ")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(xml_str)

if __name__ == "__main__":
    main()
