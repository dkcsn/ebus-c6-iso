import re
TOK = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
class Sym(str): pass
def parse(text):
    stack=[[]]
    for m in TOK.finditer(text):
        t=m.group(0)
        if t=='(':
            stack.append([])
        elif t==')':
            x=stack.pop(); stack[-1].append(x)
        elif t.startswith('"'):
            stack[-1].append(bytes(t[1:-1],'utf-8').decode('unicode_escape') if '\\' in t else t[1:-1])
        else:
            stack[-1].append(Sym(t))
    return stack[0]
def dump(x, ind=0):
    if isinstance(x,list):
        if not x: return '()'
        simple=all(not isinstance(e,list) for e in x)
        if simple: return '('+' '.join(dump(e) for e in x)+')'
        out='('+dump(x[0])
        for e in x[1:]:
            out+='\n'+'  '*(ind+1)+dump(e,ind+1)
        return out+')'
    if isinstance(x,Sym): return str(x)
    if isinstance(x,(int,float)): return repr(x)
    s=str(x).replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')
    return '"'+s+'"'
def find(lst, head):
    return [e for e in lst if isinstance(e,list) and e and e[0]==head]
def first(lst, head):
    r=find(lst,head); return r[0] if r else None
