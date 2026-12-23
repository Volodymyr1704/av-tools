const {chromium}=require('playwright');const fs=require('fs');(async()=>{const TOT=+process.argv[2],n=Math.round(TOT*30),N=4;fs.mkdirSync('fr',{recursive:true});
await Promise.all([...Array(N).keys()].map(async w=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920}});await p.goto('file://'+process.cwd()+'/scene.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
for(let i=w;i<n;i+=N){await p.evaluate(t=>seek(t),i/30);await p.screenshot({path:`fr/f${String(i).padStart(5,'0')}.png`})}await b.close()}))})()
