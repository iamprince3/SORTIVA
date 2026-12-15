// Original procedural industrial detailing. The simulation grid remains authoritative.
import * as THREE from 'three';

export function industrialDetails(geo, {root, roof, front, sides, boxG, cylG}) {
  const paint=(color,metalness=0,roughness=.72)=>new THREE.MeshStandardMaterial({color,metalness,roughness});
  const steel=paint(0x46605c,.5), zinc=paint(0xa0aca5,.55), trim=paint(0xa46736,.4);
  const concrete=paint(0x7b817c), asphalt=paint(0x494f50), tire=paint(0x232827);
  const stripe=paint(0xeee4c9), hazard=paint(0xdcb267), dock=paint(0x303e3c);
  const emissive=new THREE.MeshBasicMaterial({color:0xffedd1});
  const W=geo.width*geo.cell_m,D=geo.height*geo.cell_m,H=geo.building_ft[2]*.3048;
  const groups=new Map();
  function form(parent, mat, x,y,z,sx,sy,sz,rx=0,rz=0,g=boxG) {
    if(!groups.has(parent))groups.set(parent,new Map());
    const m=groups.get(parent);
    if(!m.has(mat))m.set(mat,new Map());
    const geometries=m.get(mat);
    if(!geometries.has(g))geometries.set(g,[]);
    geometries.get(g).push([x,y,z,sx,sy,sz,rx,rz]);
  }
  function diagonal(parent, mat, x1,y1,x2,y2,z){
    form(parent,mat,(x1+x2)/2,(y1+y2)/2,z,Math.hypot(x2-x1,y2-y1),.095,.17,0,Math.atan2(y2-y1,x2-x1));
  }
  // Truss webs, parallel light rails and shade hoods are static geometry.
  for(let z=12;z<D;z+=16){
    form(roof,steel,W/2,H-1.65,z,W,.18,.28);
    for(let x=0;x<W-12;x+=12)diagonal(roof,steel,x,H-1.6,x+12,H-.45,z);
    for(let x=10;x<W;x+=18){
      form(roof,zinc,x,H-1.75,z,6,.22,.72);
      form(roof,emissive,x,H-1.87,z,5.8,.06,.53);
    }
  }
  // Exterior wall cladding, dock seals, levelers and approach lanes.
  for(let x=1;x<W-1;x+=1.8)if(Math.abs(x-W/2)>6.3)form(front,zinc,x,H*.58,D+.61,.053,H*.83,.09);
  form(front,steel,W/2,H*.76,D+.75,W,.26,.34);
  form(front,concrete,W/2,.06,D+7,W+4,.12,13);
  form(front,steel,W/2,8.2,D+1.5,13,.18,2.4);
  for(const [edge,lanes] of [[-1,geo.inbound],[1,geo.sort]]){
    const wall=edge<0?0:W;
    for(const [,iz] of lanes){
      const z=(iz+.5)*geo.cell_m;
      const apron=wall+edge*12;
      form(sides,asphalt,apron,-.03,z,24,.09,5.3);
      form(sides,dock,wall+edge*.62,2.2,z,.4,4.28,4.36);
      form(sides,zinc,wall+edge*.9,2.2,z,.12,3.73,3.74);
      for(let k=0;k<11;k++)form(sides,steel,wall+edge*.98,.49+k*.34,z,.07,.025,3.74);
      form(sides,concrete,wall+edge*1.6,.2,z,2.9,.5,3.8);
      for(const side of [-1,1]){
        form(sides,stripe,apron,.029,z+side*2.52,23,.028,.11);
        form(sides,hazard,wall+edge*2.3,.54,z+side*2.1,.19,1.08,.19);
        form(sides,tire,wall+edge*1.05,.83,z+side*1.66,.23,.42,.45);
      }
    }
  }
  // Rack bracing and floor demarcation. Products are deliberately not static.
  for(const [x,z,w,h] of geo.racks){
    const x0=x*geo.cell_m+.34, x1=(x+w)*geo.cell_m-.34,z0=z*geo.cell_m+.35,z1=(z+h)*geo.cell_m-.35;
    for(const end of [x0,x1]) for(let level=0;level<3;level++){
      const y=.46+level*1.7;
      const slope=level%2?-.34:.34;
      form(root,steel,end,y+.83,(z0+z1)/2,.115,.115,Math.hypot(z1-z0,1.66),slope,0);
    }
    for(let j=0;j<w;j++){
      const p=(x+j+.5)*geo.cell_m;
      form(root,hazard,p,.038,z0-.52,geo.cell_m*.77,.025,.095);
      form(root,stripe,p,.045,z1+.60,geo.cell_m*.77,.025,.075);
      form(root,steel,p,1.32,z0,.055,1.33,.08);
    }
  }
  for(const [x,z] of geo.chargers){
    const p=(x+.5)*geo.cell_m,q=(z+.5)*geo.cell_m;
    form(root,dock,p,.055,q,3,.09,3.45);
    for(const side of [-1,1])form(root,hazard,p+side*1.46,.113,q,.08,.025,3.36);
    form(root,trim,p,.42,q-1.38,1.04,.64,.42);
    form(root,emissive,p,.83,q-1.16,.51,.09,.025);
  }
  // Lane-side rail guards physically belong to the picture, not the path planner.
  for(const [i,[x,z]] of [...geo.inbound,...geo.sort].entries()){
    const p=(x+.5)*geo.cell_m+(i<geo.inbound.length?-5:5),q=(z+.5)*geo.cell_m;
    for(const side of [-1,1]){
      form(root,zinc,p,1.46,q+side*1.63,7.25,.1,.105);
      for(const k of [-3.25,0,3.25])form(root,trim,p+k,.66,q+side*1.65,.125,1.34,.125);
    }
  }
  const dummy=new THREE.Object3D();
  for(const [parent,m] of groups) for(const [mat,batches] of m) for(const [geometry,items] of batches){
    const inst=new THREE.InstancedMesh(geometry,mat,items.length);
    for(const [i,a] of items.entries()){
      dummy.position.set(a[0],a[1],a[2]);dummy.scale.set(a[3],a[4],a[5]);dummy.rotation.set(a[6],0,a[7]);dummy.updateMatrix();inst.setMatrixAt(i,dummy.matrix);
    }
    inst.instanceMatrix.needsUpdate=true;inst.computeBoundingSphere();
    // Cladding and safety equipment never change robot picking or pathfinding.
    inst.userData.decorative=true;
    parent.add(inst);
  }
}
