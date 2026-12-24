"""Fetch only referenced Poly Haven CC0 assets for the offline scene rebuild."""
import os,hashlib,requests,time,concurrent.futures,sys
from pathlib import Path
from urllib.parse import urlparse
root=Path(__file__).resolve().parent/'materials'
def get(url):
    assert urlparse(url).hostname in ['api.polyhaven.com','dl.polyhaven.org']
    for i in range(3):
        try:
            r=requests.get(url,timeout=12,headers={'User-Agent':'Vermare-Penthouse-Blender/1.0'})
            r.raise_for_status()
            return r
        except Exception:
            if i==2:raise
            time.sleep(i+1)
def file(folder,name,record):
    path=(folder/name).resolve()
    assert path.is_relative_to(folder.resolve())
    if path.exists() and path.stat().st_size==record['size']:return
    path.parent.mkdir(parents=True,exist_ok=True)
    data=get(record['url']).content
    if hashlib.md5(data).hexdigest()!=record['md5']:raise ValueError(name)
    path.write_bytes(data)
def asset(name):
    try:
        index=get('https://api.polyhaven.com/files/'+name).json()
        folder=root/name
        if 'Diffuse' not in index and 'gltf' in index:
            gltf=index['gltf']['1k']['gltf']
            file(folder,name+'.gltf',gltf)
            for k,v in gltf['include'].items():file(folder,k,v)
        else:
            for a in ('Diffuse','Rough','nor_gl'):
                if a in index:
                    try:file(folder,a+'.jpg',index[a]['2k']['jpg'])
                    except requests.RequestException:
                        suffix={'Diffuse':'diff','Rough':'rough','nor_gl':'nor_gl'}[a]
                        file(folder,'textures/'+name+'_'+suffix+'_1k.jpg',index[a]['1k']['jpg'])
        print('Ready',name,flush=True)
    except Exception as e:print('FAILED',name,e,flush=True)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(asset,sys.argv[1:] or ['potted_plant_01','potted_plant_02','american_walnut_veneer','rough_linen','marble_01','dining_chair_02','modern_arm_chair_01','tea_set_01','croissant','lemon','food_lime_01','potted_plant_04','jug_01','wicker_basket_01']))
