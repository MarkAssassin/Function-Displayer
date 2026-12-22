"""Small, real-valued expression language for the plotter."""
import re
import math

import numpy as np


def root(n, x):
    # Odd integer roots are real on the negative half-axis too.
    odd = (np.mod(n, 2) == 1)
    value = np.where(odd, np.sign(x) * np.abs(x)**(1 / n), x**(1 / n))
    return np.where(n == 0, np.nan, value)


def logarithm(base, x):
    valid = np.isfinite(base) & (base > 0) & (base != 1) & (x > 0)
    return np.where(valid, np.log(x) / np.log(base), np.nan)


UNARY = {
    'sin': np.sin, 'cos': np.cos, 'tan': np.tan,
    'cot': lambda x: 1 / np.tan(x), 'sec': lambda x: 1 / np.cos(x),
    'csc': lambda x: 1 / np.sin(x),
    'arcsin': np.arcsin, 'arccos': np.arccos, 'arctan': np.arctan,
    'asin': np.arcsin, 'acos': np.arccos, 'atan': np.arctan,
    'sinh': np.sinh, 'cosh': np.cosh, 'tanh': np.tanh,
    'sqrt': np.sqrt, 'cbrt': np.cbrt, 'abs': np.abs,
    'ln': np.log, 'log': np.log, 'log10': np.log10, 'lg': np.log10,
    'log2': np.log2, 'exp': np.exp, 'sign': np.sign,
    'floor': np.floor, 'ceil': np.ceil, 'round': np.round,
    'sinc': lambda x: np.sinc(x / np.pi),
}
BINARY = {
    '+': np.add, '-': np.subtract, '*': np.multiply, '/': np.divide,
    '^': np.power, 'frac': np.divide, 'log': logarithm, 'root': root,
    'max': np.maximum, 'min': np.minimum, 'atan2': np.arctan2,
    'hypot': np.hypot, 'mod': np.mod,
}
CONSTANTS = {'pi': np.pi, 'e': np.e}
NAMES = set(UNARY) | {k for k in BINARY if len(k) > 1} | CONSTANTS.keys() | {'x', 'y'}
NUMBER = re.compile(r'(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?')
TOKEN = re.compile(NUMBER.pattern + '|log_|' + '|'.join(sorted(NAMES, key=len, reverse=True))
                   + r'|[()+*/^,|-]')
TRANSLATION = str.maketrans({
    '×': '*', '÷': '/', '·': '*', '−': '-', 'π': 'pi', '²': '^2', '³': '^3',
    '（': '(', '）': ')', '，': ',', '。': '.', '＋': '+', '＝': '=',
    '√': 'sqrt', '[': '(', ']': ')', '｜': '|',
})


class FormulaError(ValueError):
    pass


def tokenize(text, surface):
    text = text.strip().lower().translate(TRANSLATION).replace('**', '^')
    # A pasted Unicode subscript and a compact "log3(x)" mean log_3(x).
    text = re.sub(r'log([₀-₉]+)', lambda m: 'log_' + m[1].translate(
        str.maketrans('₀₁₂₃₄₅₆₇₈₉', '0123456789')), text)
    text = re.sub(r'log(?=' + NUMBER.pattern + r'\s*\()', 'log_', text)
    if '=' in text:
        left, text = text.split('=', 1)
        if re.sub(r'\s+', '', left) not in (('z', 'f(x,y)') if surface else ('y', 'f(x)')):
            raise FormulaError('请输入 z = f(x, y) 的右侧' if surface else '请输入 y = f(x) 的右侧')
    i = bars = 0
    tokens = []
    while i < len(text):
        if text[i].isspace():
            i += 1
            continue
        match = TOKEN.match(text, i)
        if not match:
            raise FormulaError(f'无法识别 “{text[i:i+7]}”')
        t = match[0]
        i = match.end()
        if t == 'y' and not surface:
            raise FormulaError('二维模式只支持变量 x')
        if t == '|':
            if bars and tokens[-1] not in ('(', ',', '+', '-', '*', '/', '^'):
                bars -= 1
                t = ')'
            else:
                bars += 1
                tokens.append('abs')
                t = '('
        tokens.append(t)
        if len(tokens) > 180:
            raise FormulaError('公式过长，请简化')
    if bars:
        raise FormulaError('缺少绝对值右边界')
    return tokens + ['']


class Formula:
    """Compile once into postfix operations, then evaluate on any NumPy grid."""
    def __init__(self, text, surface=False):
        self.tokens = tokenize(text, surface)
        self.index = 0
        self.code = []
        self.expression()
        if self.current:
            raise FormulaError(f'多余的 “{self.current}”')

    @property
    def current(self):
        return self.tokens[self.index]

    def take(self):
        token = self.current
        self.index += 1
        return token

    def close(self):
        if self.current != ')':
            raise FormulaError('缺少右括号 )')
        self.take()

    def expression(self, minimum=0):
        t = self.take()
        if t in ('+', '-'):
            self.expression(30)
            if t == '-':
                self.code.append((1, np.negative))
        elif t == '(':
            self.expression()
            self.close()
        elif t in ('x', 'y'):
            self.code.append((0, t))
        elif t in CONSTANTS:
            self.code.append((0, CONSTANTS[t]))
        elif NUMBER.fullmatch(t):
            if not math.isfinite(float(t)):
                raise FormulaError('数值过大')
            self.code.append((0, float(t)))
        elif t == 'log_':
            # log_2(x) and log_(1/2)(x) share the same postfix operation.
            if self.current == '(':
                self.take()
                self.expression()
                self.close()
            elif NUMBER.fullmatch(self.current) or self.current in ('x', 'y', 'pi', 'e'):
                self.expression(41)
            else:
                raise FormulaError('请填写对数的底数')
            if self.current != '(':
                raise FormulaError('请在底数后用括号填写真数')
            self.take()
            self.expression()
            self.close()
            self.code.append((2, logarithm))
        elif t in NAMES:
            self.function(t)
        else:
            raise FormulaError('请补全数字、变量或函数')

        while self.current and self.current not in (')', ','):
            op = self.current
            implicit = op not in ('+', '-', '*', '/', '^')
            if implicit:
                if NUMBER.fullmatch(op) and NUMBER.fullmatch(self.tokens[self.index - 1]):
                    raise FormulaError('请检查小数点或运算符')
                op = '*'
            priority = {'+': 10, '-': 10, '*': 20, '/': 20, '^': 40}[op]
            if priority < minimum:
                break
            if not implicit:
                self.take()
            self.expression(priority if op == '^' else priority + 1)
            self.code.append((2, BINARY[op]))

    def function(self, name):
        if self.current != '(':
            if name not in UNARY or self.current in ('', ')', ',', '+', '-'):
                raise FormulaError(f'请使用 {name}(…)')
            self.expression(21)
            self.code.append((1, UNARY[name]))
            return
        self.take()
        self.expression()
        if self.current == ',':
            self.take()
            self.expression()
            if name not in BINARY:
                raise FormulaError(f'{name} 只接受一个参数')
            self.code.append((2, BINARY[name]))
        elif name in UNARY:
            self.code.append((1, UNARY[name]))
        else:
            raise FormulaError(f'{name} 需要两个参数')
        self.close()

    def __call__(self, x, y=0.0):
        variables = {'x': np.asarray(x, dtype=float), 'y': np.asarray(y, dtype=float)}
        stack = []
        with np.errstate(all='ignore'):
            for arity, item in self.code:
                if arity == 0:
                    stack.append(variables[item] if isinstance(item, str) else np.float64(item))
                elif arity == 1:
                    stack[-1] = item(stack[-1])
                else:
                    right = stack.pop()
                    stack[-1] = item(stack[-1], right)
            values = np.broadcast_to(stack[0], np.broadcast(x, y).shape)
            return np.where(np.isfinite(values), values, np.nan)
