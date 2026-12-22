#pragma once
#include "geometry.hpp"

uint scramble(uint x){
    x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;return x^(x>>16);
}
float rand01(uint x){return (scramble(x)>>8)*(1.f/16777216.f);}
float noise(float x,float y){
    int i=floorf(x),j=floorf(y);
    float a=x-i,b=y-j;
    a=a*a*(3-2*a);b=b*b*(3-2*b);
    uint h=uint(i)*9781u+uint(j)*6271u;
    return mix(mix(rand01(h),rand01(h+9781),a),mix(rand01(h+6271),rand01(h+16052),a),b);
}
float clouds(float x,float y){
    return .54f*noise(x,y)+.27f*noise(x*2.1f+6,y*2.1f)+
           .13f*noise(x*4.2f,y*4.2f+6)+.06f*noise(x*8.4f,y*8.4f);
}
V sky(V d,float sun){
    float h=sat(d.z);
    V blue=mix(V{1.10,.73,.45},V{.24,.49,.81},1-expf(-6.1f*h));
    blue=mix(blue,V{.065,.19,.49},smooth(.17,.91,h));
    if(h>.036f){
        float x=2.1f*d.x/(h+.03f),y=5.2f*d.y/(h+.03f);
        float cirrus=smooth(.53,.79,clouds(x+.47f*y,y+noise(x,y)))*smooth(.03,.18,h);
        blue=mix(blue,V{1.12,.91,.74},.32f*cirrus);
    }
    float r=max(0.f,1-sun);
    float glow=.38f*expf(-7*r)+.62f*expf(-80*r)+.00022f/(r+.000035f);
    float disc=8*smooth(.000026,.000014,r);
    return blue+V{1,.72,.41}*(glow+disc);
}

struct Surface {
    V color,normal;
    float gloss=0,shine=0,transmit=0;
};
Surface finish(const Shape &s,V p,V local,V n,V col,float u,float v,float dist,float footprint){
    V c=s.base;
    float shine=0,gloss=0,transmit=0;
    switch(s.kind){
    case sand:{
        // Wind-scoured hollows, patches of gravel, changing ripple direction.
        float x=p.x,y=p.y;
        float broad=noise(.032f*x,.044f*y);
        float slope=noise(.14f*x+.04f*y,.12f*y);
        float drift=clouds(.58f*x+.31f*y+1.2f*slope,.61f*y-.27f*x+.6f*broad);
        float flat=col.x;
        float mask=smooth(.27,.82,slope+.28f*(broad-.5f))*(1-.8f*flat);
        float bend=(x*.90f+.23f*y+1.46f*slope+3.7f*broad+.095f*drift);
        float micro=cosf(27*bend+1.5f*drift)*smooth(.12,.023,footprint);
        float major=cosf(4.1f*bend+1.6f*slope)*smooth(.73,.082,footprint);
        float dune=.067f*major+.155f*micro;
        float grain=noise(x*53,y*53)-.5f;
        float fine=smooth(.085,.003,footprint);
        n=unit(n+V{dune*mask+.115f*grain*fine,dune*(.10f+.23f*slope)*mask,0});
        c=mix(V{.57,.305,.135},V{.77,.506,.257},.71f*broad+.29f*drift);
        c=mix(c,V{.39,.24,.151},flat*(.025f+.43f*drift));
        float gravel=smooth(.48,.72,drift)*smooth(.3,.7,grain+.5f)*fine;
        c=c*(1-.23f*flat*gravel);
        c=c*(.93f+.10f*slope+.13f*grain*fine+.095f*(drift-.5f));
        break;
    }
    case skin:{
        c=dot(col,col)>.001f?col:V{.385,.182,.095};
        float grain=noise(local.x*590,local.z*590)-.5f;
        c=c*(.98f+.065f*grain);
        n=unit(n+V{grain*.034f,0,grain*.04f});
        gloss=.072f;shine=24;transmit=.058f;
        break;
    }
    case eye:{
        V e=unit(local);
        float a=1-e.y;
        float fiber=noise(29*e.x,29*e.z);
        c=mix(V{.008,.003,.002},V{.157,.052,.009},(.35f+.65f*fiber)*smooth(.011,.024,a));
        c=mix(c,V{.018,.007,.003},smooth(.081,.108,a));
        c=mix(c,V{.57,.454,.38},smooth(.10,.124,a));
        gloss=1.25f;shine=270;break;
    }
    case shemagh:{
        float a=fract(u*80),b=fract(v*80);
        float red=(a<.5f&&b<.5f)||((a<.5f)!=(b<.5f)&&fract((a+b)*2)<.5f);
        float thread=sinf(u*5200)*sinf(v*5200)*smooth(.001,.0002,footprint);
        c=mix(V{.91,.855,.79},V{.55,.012,.022},mix(red,.51f,smooth(.0015,.007,footprint)))*(.98f+.075f*thread);
        transmit=.10f;break;
    }
    case agal:{
        c=V{.016,.014,.013}*(1+.53f*sinf(1100*u+6.28f*v));gloss=.009f;shine=7;break;
    }
    case cuff:{
        float a=abs(fract(u*9)-.5f)+abs(fract(v*16)-.5f);
        c=mix(V{.37,.021,.014},V{.87,.67,.42},smooth(.46,.51,a));
        c=mix(c,V{.019,.013,.026},smooth(.081,.054,abs(a-.735f)));
        c=mix(c,V{.17,.064,.026},smooth(.38,.41,abs(u-.5f)));
        c=c*(.90f+.12f*sinf(u*520)*sinf(v*620));
        break;
    }
    case plumage:case wing:{
        float q=abs(v-.5f);
        c=col*(.885f+.10f*cosf((u-.56f*q)*101));
        transmit=.19f;gloss=.035f;shine=18;break;
    }
    case prim:case sec:case hprim:case hsec:{
        float q=abs(v-.5f);
        bool falcon=s.kind==prim||s.kind==sec;
        float fr=s.kind==prim?9.f:6.f;
        float veins=u-.55f*q;
        float edge=max(smooth(.39,.5,q),smooth(.93,.997,u));
        if(falcon){
            float pattern=sinf((u-.118f*q+.029f*noise(u*16,v*6))*fr*2*pi);
            c=mix(c,V{.42,.28,.152},smooth(.15,.69,pattern)*smooth(.82,.50,v)*.83f);
            c=mix(c,V{.49,.315,.173},edge*.72f);
            if(n.z<-.13f)c=mix(c,V{.58,.48,.36},.50f);
        }else{
            c=mix(c,V{.91,.85,.74},smooth(.85,.965,u)*.3f);
        }
        c=mix(c,V{.30,.20,.12},smooth(.023,.009,q)*.85f);
        c=c*(.91f+.085f*cosf(veins*398)+.09f*(noise(8*u,9*v)-.5f));
        transmit=.19f+.43f*edge;gloss=.041f;shine=16;break;
    }
    case beak:c=mix(V{.18,.12,.04},V{.012,.013,.017},smooth(.05,.63,u));break;
    case brass:c={.80,.56,.22};gloss=.78f;shine=145;break;
    case claw:gloss=.20f;shine=72;break;
    case stone:case bush:
        c=c*(.73f+.49f*noise(p.x*9,p.y*9));break;
    case leather:case thobe:case foot:
        c=c*(.91f+.16f*noise(local.x*180,local.z*190));gloss=.022;shine=13;break;
    default:break;
    }
    return {c,n,gloss,shine,transmit};
}

RTCRay ray(V p,V d,float near,float far){
    return {p.x,p.y,p.z,near,d.x,d.y,d.z,0,far,~0u,0,0};
}
struct Pixel{V color;float depth;};
Pixel trace(const World &w,const Camera &cam,V d,float pitch,uint seed){
    RTCRayHit h;
    h.ray=ray(cam.origin,d,.003f,14000);
    h.hit.geomID=~0u;
    rtcIntersect1(w.scene,&h,nullptr);
    float sun=dot(cam.sun,d);
    if(h.hit.geomID==~0u)return {sky(d,sun),15000};
    uint id=h.hit.instID[0];
    const Shape &s=w.shapes[w.ids[id]];
    float z=h.ray.tfar;
    V p=cam.origin+d*z;
    const Tri &f=s.tri[h.hit.primID];
    auto &a=s.vert[f.a],&b=s.vert[f.b],&c=s.vert[f.c];
    float u=h.hit.u,v=h.hit.v,r=1-u-v;
    V local=a.p*r+b.p*u+c.p*v;
    V normal=w.poses[id].normal(a.n*r+b.n*u+c.n*v);
    if(dot(normal,d)>0)normal=normal*(-1);
    auto m=finish(s,p,local,normal,a.col*r+b.col*u+c.col*v,a.u*r+b.u*u+c.u*v,a.v*r+b.v*u+c.v*v,z,z*pitch);
    V n=m.normal;
    float ndl=dot(n,cam.sun);
    float eps=min(.028f,max(.00009f,z*.00012f));
    if(s.kind==sand)eps=max(eps,.004f);
    float light=0;
    if(ndl>0||m.transmit>0){
        auto shadow=ray(p+normal*eps,cam.sun,eps,3000);
        rtcOccluded1(w.scene,&shadow,nullptr);
        light=shadow.tfar>=0?1.f:0.f;
    }
    float occlusion=1;
    if(z<3.2f && s.kind!=sand && s.kind!=leather){
        // Short range cavity test and warm sand bounce in the shadows.
        V hemi=unit(n+unit(V{rand01(seed)-.5f,rand01(seed+1)-.5f,rand01(seed+2)-.5f}));
        auto ao=ray(p+normal*eps,hemi,eps,.052f);
        rtcOccluded1(w.scene,&ao,nullptr);
        if(ao.tfar<0)occlusion=.65f;
    }
    V fill=mix(V{.40,.225,.143},V{.28,.364,.51},sat(.53f+.46f*n.z));
    float wrap=s.kind==skin?.18f:.02f;
    V lit=fill*occlusion+V{1.68f,1.24f,.80f}*(light*sat((ndl+wrap)/(1+wrap))+
            m.transmit*sat(-ndl)*(.35f+.65f*light));
    // Warm indirect light from the upward-facing dunes.
    if(s.kind==wing||s.kind==prim||s.kind==sec)
        lit=lit+V{.16,.116,.086};
    if(s.kind==skin||s.kind==eye||s.kind==thobe||s.kind==shemagh)
        lit=lit+V{.33,.206,.139}*sat(.4f+.6f*dot(n,unit(V{.7,.6,.26})));
    V result=m.color*lit;
    if(m.gloss>0){
        float h=sat(dot(n,unit(cam.sun-d)));
        result=result+V{1,.85,.65}*(light*m.gloss*powf(h,m.shine));
        if(s.kind==eye){
            float catchlight=sat(dot(n,unit(cam.right()*.22f+cam.up()*.27f-d)));
            result=result+V{1,.91,.80}*(1.65f*powf(catchlight,330));
        }
    }
    if(s.kind==leather && z<.07f)result=result*.014f;
    float haze=1-expf(-z/1270);
    result=mix(result,mix(V{.80,.58,.411},V{1.21,.85,.49},powf(sat(sun),8)),haze);
    return {result,z};
}
