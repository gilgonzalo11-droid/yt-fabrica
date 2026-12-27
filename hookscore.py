import re

TRIGGERS = {"cerebro","dopamina","disciplina","procrastinación","procrastinás","hábito","hábitos","mañana","noche","am","pm","segundos","minutos","trampa","error","mentira","biología","voluntad","culpa","ansiedad","foco","constancia","adicto","sistema"}

def score_hook(text):
    t = str(text).strip()
    tl = t.lower()
    words = re.findall(r"\w+", tl)
    pts = 50
    motivos = []

    if 6 <= len(words) <= 22:
        pts += 12
        motivos.append("largo óptimo")
    elif len(words) > 30:
        pts -= 10
        motivos.append("muy largo")

    if re.search(r"\b(\d+|un|una|dos|tres|cuatro|cinco|siete|diez)\b", tl) or re.search(r"\b\d{1,2}\s*(am|pm|hs|horas|minutos|segundos|días)\b", tl):
        pts += 15
        motivos.append("hora/número concreto")

    if any(w in words for w in ["vos","tu","tus","te","tenés","hacés","dejás","estás","mirás","sabés"]):
        pts += 10
        motivos.append("voseo directo")

    hits = sum(1 for w in words if w in TRIGGERS)
    pts += min(hits * 7, 21)
    if hits:
        motivos.append(f"{hits} gatillos")

    if "?" in t or any(k in tl for k in ["por qué","nadie te dice","trampa","peor hora","dejé de","antes de rendirte","no es falta"]):
        pts += 12
        motivos.append("bucle abierto")

    for cliche in ["en este video","hola a todos","bienvenidos","increíble","sumérgete","desbloquea","en el mundo de hoy"]:
        if cliche in tl:
            pts -= 30
            motivos.append(f"cliché: {cliche}")

    pts = max(0, min(100, pts))
    return {"hook": t, "score": pts, "motivos": ", ".join(motivos)}

def rank_hooks(hooks_list):
    scored = [score_hook(h) for h in hooks_list if str(h).strip()]
    return sorted(scored, key=lambda x: x["score"], reverse=True)
