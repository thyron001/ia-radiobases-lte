from pathlib import Path
p = Path("sections/04_Metodologia.tex")
s = p.read_text(encoding="utf-8")
def rep(a, b):
    global s
    assert a in s, a[:60]
    s = s.replace(a, b)
rep("El índice de posición topográfica (\gls{TPI}) mide si un punto", "El \gls{TPI} mide si un punto")
rep("\begin{longtable}{>{\raggedright\arraybackslash}p{2.0cm} >{\raggedright\arraybackslash}p{4.7cm} >{\raggedright\arraybackslash}p{3.9cm} >{\raggedright\arraybackslash}p{2.2cm} c}",
    "{\footnotesize\setlength{\tabcolsep}{3pt}\n\begin{longtable}{>{\raggedright\arraybackslash}p{1.8cm} >{\raggedright\arraybackslash}p{4.4cm} >{\raggedright\arraybackslash}p{5.0cm} >{\raggedright\arraybackslash}p{2.3cm} c}")
rep("\end{longtable}", "\end{longtable}}")
rep("""        \foreach \c in {1,...,5} {
            \node at (\c,0.2) {Pliegue \c};
        }""", """        \node at (3,1.1) {Pliegue};
        \foreach \c in {1,...,5} {
            \node at (\c,0.2) {\c};
        }""")
p.write_text(s, encoding="utf-8")
print("ok")
