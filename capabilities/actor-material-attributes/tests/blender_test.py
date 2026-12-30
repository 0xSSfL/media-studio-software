import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from actor_color_attributes import transfer,required_color_layers
def mesh(name,faces):
    m=bpy.data.meshes.new(name);m.from_pydata([(0,0,0),(1,0,0),(0,1,0),(1,1,0)],[],faces);m.update();return m
a=mesh('source',[(0,1,2),(1,3,2)]);b=mesh('target',[(0,1,2),(1,3,2)]);c=mesh('wrong',[(0,1,3),(0,3,2)])
attr=a.color_attributes.new(name='skin tone',type='FLOAT_COLOR',domain='POINT')
for i,p in enumerate(attr.data):p.color=(.1*i,.2,.3,1)
co=a.color_attributes.new(name='edge tint',type='FLOAT_COLOR',domain='CORNER')
for i,p in enumerate(co.data):p.color=(.05*i,.4,.1,1)
m=bpy.data.materials.new('skin');m.use_nodes=True;n=m.node_tree.nodes.new('ShaderNodeVertexColor');n.layer_name='skin tone';assert required_color_layers([m])==['skin tone']
receipt=transfer(a,b,['skin tone','edge tint']);assert len(receipt['attributes'])==2
for attrname in ('skin tone','edge tint'):
 for x,y in zip(a.color_attributes[attrname].data,b.color_attributes[attrname].data):assert max(abs(q-r) for q,r in zip(x.color,y.color))<1e-6
try:transfer(a,c,['skin tone']);raise AssertionError('bad topology allowed')
except ValueError:assert len(c.color_attributes)==0
try:transfer(a,b,['missing']);raise AssertionError('missing source allowed')
except ValueError:assert len(b.color_attributes)==2
print('PASS: direct shader dependency detection, POINT+CORNER exact transfer, invalid topology rejection, missing source rejection')
