.pragma library
// 29/11 (ele, no ensaio: "tem que ficar igual tá na coletânea"): a cifra desenha como o livro impresso. A INSTRUÇÃO
// (não se canta) sai em itálico negrito, na cor da letra; os acordes que estão DENTRO da linha ("na": Introdução,
// Instrumentos, "(G7 para repetir)") saem na cor de acorde. O resto é letra. Usado pelo Painel e pelo Palco.
var PADROES = [/^\s*(introdu\S*|instrumentos?|final|solo)\s*:/i,
               /^\s*(tonalidade|ritmo|cantar a .*estrofe|repet(ir|e) (o|a) |\(como anotado).*/i,
               /para repetir\)?/i, /^\s*\(bis[^)]*\)\s*$/i, /\(n[aã]o cantar[^)]*\)/i, /\|\s*(bis|no|final)?\s*$/i]

function esc(s) {
    return String(s).split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;").split(" ").join("&nbsp;")
}

// t = a linha; na = [[coluna, tamanho], ...] dos acordes dentro dela. Devolve o HTML (StyledText) ou null se é só letra
function marcar(t, na, cor) {
    var est = []                              // por caractere: 0 letra, 1 instrução, 2 acorde
    for (var i = 0; i < t.length; i++) est.push(0)
    var marcou = false
    for (var p = 0; p < PADROES.length; p++) {
        var m = PADROES[p].exec(t)
        if (m) { marcou = true; for (var k = m.index; k < m.index + m[0].length && k < t.length; k++) est[k] = 1 }
    }
    for (var j = 0; na && j < na.length; j++) {
        marcou = true
        for (var q = na[j][0]; q < na[j][0] + na[j][1] && q < t.length; q++) est[q] = 2
    }
    if (!marcou) return null
    var out = "", ini = 0
    for (var n = 1; n <= t.length; n++) {
        if (n === t.length || est[n] !== est[ini]) {
            var pedaco = esc(t.slice(ini, n))
            out += est[ini] === 1 ? "<b><i>" + pedaco + "</i></b>" : (est[ini] === 2 ? "<font color=\"" + cor + "\"><b>" + pedaco + "</b></font>" : pedaco)
            ini = n
        }
    }
    return out
}
