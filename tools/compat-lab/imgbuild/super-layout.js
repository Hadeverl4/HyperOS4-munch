#!/usr/bin/env node
'use strict';
// Size budget for a munch super (slot a) holding the v1 test images. Computes
// only; does NOT create super.img, an lpmake command or anything flashable.
const fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'..','..','..'),rel=p=>path.join(root,p);
const meta=JSON.parse(fs.readFileSync(rel('logs/munch_super_metadata.json'),'utf8'));
const group=meta.groups.find(g=>g.name==='qti_dynamic_partitions_a');
const dev=meta.devices[0];
// node super-layout.js [v1|v2|v3|v4|v5]
// v4: PC-only globalization test product (GmsCore base + vi-VN) and mi_ext v2; NO super image is written.
// v5: PC-only Gboard addition to v4 product; still NO super image, no vbmeta, NO FLASH.
const variant=process.argv[2]||'v1';
if(!['v1','v2','v3','v4','v5'].includes(variant))throw Error('variant must be v1, v2, v3, v4 or v5');
const pm=variant==='v5'?['work/compat-lab/globalization-v5/out/product.img','work/compat-lab/test-images-v2/out/mi_ext.img','PC-only product v5, v4 + Google-signed Gboard (not flashable)']
 :variant==='v4'?['work/compat-lab/globalization-v4/out/product.img','work/compat-lab/test-images-v2/out/mi_ext.img','PC-only product v4, source v3 + GmsCore base/vi-VN (not flashable)']
 :variant==='v3'?['work/compat-lab/test-images-v3/out/product.img','work/compat-lab/test-images-v2/out/mi_ext.img','rebuilt donor image + munch properties (+ munch device overlays in product)']
 :variant==='v2'?['work/compat-lab/test-images-v2/out/product.img','work/compat-lab/test-images-v2/out/mi_ext.img','rebuilt donor image + munch properties']
 :['work/pudding/partitions/product.img','work/pudding/partitions/mi_ext.img','donor, unmodified'];
const parts=[
 ['system_a','work/compat-lab/test-images-v1/out/system.img','rebuilt donor system + overlay'],
 ['system_ext_a','work/compat-lab/test-images-v1/out/system_ext.img','rebuilt donor system_ext + overlay'],
 ['product_a',pm[0],'product: '+pm[2]],
 ['mi_ext_a',pm[1],'mi_ext: '+pm[2]],
 ['vendor_a','work/munch/partitions/vendor_a.img','stock munch vendor, unmodified'],
 ['odm_a','work/munch/partitions/odm_a.img','stock munch odm, unmodified']
];
const ALIGN=dev.alignment; // extents are aligned to this on the block device
const up=(n,a)=>Math.ceil(n/a)*a;
let sum=0,aligned=0;
const rows=parts.map(([name,file,what])=>{
 const bytes=fs.statSync(rel(file)).size;
 if(bytes%4096)throw Error(name+' size is not a multiple of 4096');
 const stock=(meta.partitions.find(p=>p.name===name)||{}).bytes;
 if(stock===undefined)throw Error('stock super has no partition '+name);
 sum+=bytes;aligned+=up(bytes,ALIGN);
 return {name,file,what,bytes,stockBytes:stock,deltaBytes:bytes-stock};
});
const usable=dev.sizeBytes-dev.firstLogicalSector*512;
const out={variant,status:'SIZE_BUDGET_ONLY_NO_SUPER_IMAGE_BUILT',group:group.name,groupMaximumBytes:group.maximumBytes,
 superDeviceBytes:dev.sizeBytes,usableAfterMetadataBytes:usable,alignmentBytes:ALIGN,partitions:rows,
 totalBytes:sum,totalAlignedBytes:aligned,freeInGroupBytes:group.maximumBytes-aligned,
 fits:aligned<=group.maximumBytes&&aligned<=usable,
 notes:['Slot b partitions stay empty (as in the stock fastboot image).',
  'munch vendor fstab already declares mi_ext as a logical partition mounted at /mnt/vendor/mi_ext.',
  'system/system_ext/product are listed with avb=vbmeta_system in the munch fstab: modified images do not match the stock vbmeta chain; AVB handling is undecided and nothing here is signed.']};
fs.writeFileSync(rel('logs/compat-lab/test-images-'+variant+'-super-layout.json'),JSON.stringify(out,null,2)+'\n');
const gib=n=>(n/2**30).toFixed(3)+' GiB';
console.log('fits='+out.fits,'total='+gib(sum),'aligned='+gib(aligned),'groupMax='+gib(group.maximumBytes),'free='+gib(out.freeInGroupBytes));
for(const r of rows)console.log(' ',r.name,r.bytes,'(stock '+r.stockBytes+', delta '+r.deltaBytes+')');
