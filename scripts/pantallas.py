from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys,hashlib,zlib,xml.etree.ElementTree as ET
dest=Path(sys.argv[1])
dest.mkdir(exist_ok=True)
TOCHASH='3480290e79753663ac631c6e654fc27aa43254cd'
pkg=Path('../Tahoe/InstallAssistant.pkg')
if pkg.is_file():
 lines=[]
 with pkg.open('rb') as f:
  f.seek(28)
  toc=f.read(4329)
  assert hashlib.sha1(toc).hexdigest()==TOCHASH
  lines.append(f'28 4329 {TOCHASH}')
  for d in ET.fromstring(zlib.decompress(toc)).findall('.//file/data'):
   lines.append(f"{4357+int(d.findtext('offset'))} {d.findtext('length')} {d.findtext('archived-checksum')}")
else:
 lines=Path(__file__).with_name('tahoe-26.7.5.manifest').read_text().splitlines()
assert lines and lines[0]==f'28 4329 {TOCHASH}' and len(lines)==6
(dest/'manifest').write_text('\n'.join(lines)+'\n')
blue='#006adc'
ink='#252832'
muted='#515c70'

def make_icon(size):
 icon=Image.new('RGB',(360,360))
 a=ImageDraw.Draw(icon)
 for y in range(360):a.line((0,y,360,y),(66+y//2,112+y//3,208))
 a.ellipse((208,72,273,137),'#fff0bf')
 for color,pts in [('#afc9fb',[(0,173),(80,111),(128,155),(165,96),(320,199),(360,130)]),('#5186ca',[(0,125),(87,193),(144,151),(239,216),(360,144)]),('#184d86',[(0,185),(110,224),(196,190),(267,215),(360,171)])]:
  a.polygon(pts+[(360,360),(0,360)],color)
 for y in range(218,360):a.line((0,y,360,y),(32,171-(y-218)//2,216-(y-218)//3))
 a.polygon([(0,211),(124,268),(0,341)],'#123a60')
 a.polygon([(360,190),(229,282),(360,300)],'#143462')
 mask=Image.new('L',icon.size)
 ImageDraw.Draw(mask).ellipse((1,1,358,358),fill=255)
 icon.putalpha(mask)
 return icon.resize((size,size),Image.Resampling.LANCZOS)

def font(size,bold):
 return ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',size)

# --- menu principal ---
im=Image.new('RGB',(800,600),'#f6f7fa')
d=ImageDraw.Draw(im)
def mt(x,y,s,size=16,color=ink,bold=False,anchor='mm'):
 d.text((x,y),s,font=font(size,bold),anchor=anchor,fill=color)
mt(38,36,'MacBoot',21,bold=True,anchor='lm')
mt(760,36,'Preparación de macOS    /    0.24',14,'#52586a',anchor='rm')
icon=make_icon(112)
im.paste(icon,(344,86),icon)
mt(400,238,'Preparar macOS Tahoe',29,bold=True)
mt(400,274,'Elige una opción. Puedes usar el ratón o el teclado.',15,muted)
for y,label,estilo in [(318,'Instalar macOS','blue'),(372,'Verificar paquete de Apple','outline'),(426,'Preparar disco','outline'),(480,'Apagar','outline')]:
 if estilo=='blue':
  d.rounded_rectangle((220,y,580,y+46),12,fill=blue)
  mt(400,y+23,label,16,'white',True)
 else:
  d.rounded_rectangle((220,y,580,y+46),12,fill='white',outline='#cfd6e2',width=2)
  mt(400,y+23,label,16,ink,True)
mt(400,560,'Flechas o Tab: mover   ·   Enter: aceptar   ·   Ratón: clic',11,muted)
(dest/'inicio').write_bytes(im.tobytes('raw','BGRX'))
im.save('../MacBoot-024-menu.png')

# --- pantallas de preparación de disco ---
disk_screens=[
 ('disco_conf','Preparar disco',['Se reducirá la partición de Ubuntu para liberar hasta 300 GB','y se creará una partición MacBoot. Ubuntu seguirá arrancando igual.'],'Preparar disco','Cancelar',False),
 ('disco_progreso','Preparando disco',['Comprobando y redimensionando las particiones.','No apagues el equipo.'],None,None,True),
 ('disco_ok','Disco preparado',['La partición MacBoot se creó correctamente.','Ubuntu conserva sus datos y su arranque.'],'Volver al inicio',None,False),
 ('disco_error','No se pudo preparar el disco',['Comprueba que el disco interno tenga Ubuntu','y vuelve a intentarlo.'],'Reintentar','Volver',False),
]
for key,title,lines,primary,secondary,progress in disk_screens:
 im=Image.new('RGB',(800,600),'#f6f7fa')
 d=ImageDraw.Draw(im)
 def text(x,y,s,size=16,color=ink,bold=False,anchor='mm'):
  d.text((x,y),s,font=font(size,bold),anchor=anchor,fill=color)
 text(38,36,'MacBoot',21,bold=True,anchor='lm')
 text(760,36,'Preparar disco    /    0.24',14,'#52586a',anchor='rm')
 icon=make_icon(136)
 im.paste(icon,(332,88),icon)
 text(400,315 if progress else 296,title,30,bold=True)
 y0=356 if progress else 344
 for i,line in enumerate(lines):
  text(400,y0+i*28,line,17,muted)
 if progress:
  d.rounded_rectangle((180,438,620,458),10,'#d9dfe8')
 else:
  d.line((0,490,800,490),'#dadee8')
  text(400,585,'Tab o flechas: mover   ·   Enter: aceptar   ·   Esc: volver',10,'#5b6475')
  if secondary:
   d.rounded_rectangle((291,521,511,569),13,fill='white',outline='#cfd6e2',width=2)
   text(401,545,secondary,16,ink,True)
  if primary:
   d.rounded_rectangle((531,521,765,569),13,fill=blue)
   text(648,545,primary,16,'white',True)
 (dest/key).write_bytes(im.tobytes('raw','BGRX'))

# --- pantallas del asistente ---
screens=[
 ('descarga','Descargando macOS Tahoe','Puedes dejar esta ventana abierta. La descarga continúa mientras tanto.',0,'Volver','Apagar',True,'blue'),
 ('descarga_error','Descarga interrumpida','Revisa la conexión y vuelve a intentarlo.',0,'Reintentar','Volver',False,'blue'),
 ('listo','macOS Tahoe','El paquete está listo. Comprueba sus cinco componentes.',1,'Verificar paquete','Volver',False,'blue'),
 ('progreso','Verificando macOS Tahoe','Comprobando el catálogo y los cinco componentes del paquete.',1,'Cancelar',None,True,'gray'),
 ('ok','El paquete está completo','El índice y los cinco componentes coinciden con el catálogo de Apple.',2,'Continuar','Volver',False,'blue'),
 ('error','No se pudo verificar el paquete','El archivo no coincide con el catálogo de Apple o no se pudo leer.',1,'Reintentar','Volver',False,'blue'),
 ('siguiente','Preparar el arranque','Falta crear un medio de arranque compatible para la máquina virtual.',3,'Finalizar','Verificar de nuevo',False,'blue'),
 ('sin_medio','Conecta el paquete de Apple','No se encontró el paquete en modo de solo lectura (MBAPPLE14).',1,'Volver al inicio',None,False,'blue'),
]
for key,title,description,stage,primary,secondary,progress,pstyle in screens:
 im=Image.new('RGB',(800,600),'#f6f7fa')
 d=ImageDraw.Draw(im)
 def text(x,y,s,size=16,color=ink,bold=False,anchor='mm'):
  d.text((x,y),s,font=font(size,bold),anchor=anchor,fill=color)
 text(38,36,'MacBoot',21,bold=True,anchor='lm')
 text(760,36,'Preparación de macOS    /    0.24',14,'#52586a',anchor='rm')
 for i,s in enumerate(['Descarga','Verificación','Resultado','Arranque']):
  x=138+i*174
  if i<3:d.line((x+65,91,x+110,91),'#d2d8e1',2)
  color=blue if i<=stage else '#63697b'
  if i<stage:
   d.line([(x-54,91),(x-48,97),(x-34,82)],fill=blue,width=3,joint='curve')
   text(x+12,91,s,15,color,True)
  else:
   text(x,91,str(i+1)+'   '+s,15,color,True)
 icon=make_icon(146)
 im.paste(icon,(327,142),icon)
 text(400,325 if progress else 333,title,32,bold=True)
 text(400,372 if progress else 380,description,17,muted)
 text(400,412 if progress else 427,'Tahoe 26.7.5    •    18,39 GB    •    Solo lectura',16,blue,True)
 if progress:
  d.rounded_rectangle((180,438,620,458),10,'#d9dfe8')
 d.line((0,490,800,490),'#dadee8')
 text(36,533,'Tab o flechas: mover   ·   Ratón: clic',10,'#5b6475',anchor='lm')
 text(36,551,'Enter: aceptar   ·   Esc: volver',10,'#5b6475',anchor='lm')
 if secondary:
  d.rounded_rectangle((291,521,511,569),13,fill='white',outline='#cfd6e2',width=2)
  text(401,545,secondary,16,ink,True)
 fill='#54687b' if pstyle=='gray' else blue
 d.rounded_rectangle((531,521,765,569),13,fill=fill)
 text(648,545,primary,16,'white',True)
 (dest/key).write_bytes(im.tobytes('raw','BGRX'))
 if key=='ok':im.save('../MacBoot-023.png')
