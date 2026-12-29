from pathlib import Path
text=Path('kernel.cpp').read_text().replace('void fill(','void part(').replace('double k,C*Z){','double k,C*Z,int shared){').replace('  const T&A=t[i];const T&B=t[j];Moment m;', '''
  if(shared>0 && std::max({abs(edges[3*i]),abs(edges[3*i+1]),abs(edges[3*i+2]),
             abs(edges[3*j]),abs(edges[3*j+1]),abs(edges[3*j+2])})<=shared)continue;
  const T&A=t[i];const T&B=t[j];Moment m;''')
Path('part.cpp').write_text(text)
