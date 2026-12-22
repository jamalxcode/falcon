#pragma once
#include "rt.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <omp.h>
using namespace std;
using uint=unsigned;
constexpr float pi=3.14159265359f;
struct V {
    float x=0,y=0,z=0;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(V b) const {return {x*b.x,y*b.y,z*b.z};}
    V operator*(float b) const {return {x*b,y*b,z*b};}
    V operator/(float b) const {return *this*(1/b);}
};
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
float norm(V a){return sqrtf(dot(a,a));}
V unit(V a){return a/sqrtf(dot(a,a)+1.e-21f);}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float sat(float x){return min(1.f,max(0.f,x));}
float sq(float x){return x*x;}
float smooth(float a,float b,float x){
    float t=sat((x-a)/(b-a));return t*t*(3-2*t);
}
template<class T> T mix(T a,T b,float w){return a+(b-a)*w;}
float fract(float x){return x-floorf(x);}
struct Pose {
    float m[12],active;
    V rot(V n) const {
        return {n.x*m[0]+n.y*m[1]+n.z*m[2],n.x*m[4]+n.y*m[5]+n.z*m[6],n.x*m[8]+n.y*m[9]+n.z*m[10]};
    }
    V normal(V n)const {
        auto l=[](float a,float b,float c){return 1/(a*a+b*b+c*c+1e-25f);};
        return unit(rot({n.x*l(m[0],m[4],m[8]),n.y*l(m[1],m[5],m[9]),n.z*l(m[2],m[6],m[10])}));
    }
};
struct Camera {
    V origin;
    float m[9],halfAngle,focus,lid,hood,time,speed;
    V prey, sun;
    V right()const{return {m[0],m[3],m[6]};}
    V up()const{return {m[2],m[5],m[8]};}
    V forward()const{return {m[1],m[4],m[7]};}
    float radius()const{return sinf(halfAngle*pi/360);}
    V project(V p)const{
        V d=unit(p-origin);
        float s=1/(radius()*sqrtf(max(.00001f,2+2*dot(d,forward()))));
        return {dot(d,right())*s,dot(d,up())*s,0};
    }
};
struct Vertex{V p,n;float u,v;V col;};
struct Tri{uint a,b,c;};
enum Kind{plain,sand,skin,eye,shemagh,agal,cuff,plumage,wing,prim,sec,hprim,hsec,beak,leather,brass,claw,bush,stone,thobe,foot};
Kind material(string name){
    for(auto &ch:name)if(ch=='.'){name=name.substr(0,name.find('.'));break;}
    static const vector<pair<string,Kind>> table={{"sand",sand},{"skin",skin},{"eyeball",eye},{"shemagh",shemagh},
        {"agal",agal},{"cuff",cuff},{"wingskin",wing},{"prim",prim},{"sec",sec},{"hprim",hprim},{"hsec",hsec},
        {"trunk",plumage},{"trouser",plumage},{"plumage",plumage},{"beak",beak},{"leather",leather},
        {"brass",brass},{"snap",brass},{"claw",claw},{"bush",bush},{"stone",stone},{"thobe",thobe},{"footskin",foot}};
    for(auto &p:table)if(p.first==name)return p.second;
    return plain;
}
struct Shape {
    vector<Vertex> vert;
    vector<Tri> tri;
    V base;
    Kind kind;
    RTCScene scene;
    RTCGeometry mesh;
    vector<array<V,2>> stream;
};
template<class T> void readall(ifstream& f,T* p,size_t n=1){
    if(!f.read((char*)p,n*sizeof(T)))throw runtime_error("Incomplete scene cache");
}
struct World {
    vector<Shape> shapes;
    vector<Pose> poses;
    vector<unsigned> ids,skinned;
    vector<RTCGeometry> instances;
    RTCScene scene;
    RTCDevice device;
    unsigned moving;
    Camera cameras[900];
    static void error(void*,RTCError,const char* reason){cerr<<reason<<endl;abort();}
    void pose(uint j){
        auto inst=instances[j];
        if(poses[j].active>0){
            rtcEnableGeometry(inst);
            rtcSetGeometryTransform(inst,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,poses[j].m);
        }else rtcDisableGeometry(inst);
        rtcCommitGeometry(inst);
    }
    World(){
        device=rtcNewDevice(nullptr);
        rtcSetDeviceErrorFunction(device,error,nullptr);
        scene=rtcNewScene(device);
        rtcSetSceneFlags(scene,RTC_SCENE_FLAG_DYNAMIC);
        rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_LOW);
        ifstream c("build/cache/camera.bin",ios::binary);
        readall(c,cameras,900);
        ifstream f("build/cache/scene.bin",ios::binary);
        uint count,total,flex;
        readall(f,&count);readall(f,&total);readall(f,&moving);readall(f,&flex);
        shapes.resize(count);poses.resize(total);ids.resize(total);instances.resize(total);
        skinned.resize(flex);
        for(auto &s:shapes){
            char name[48]; uint nv,nt;
            readall(f,name,48);readall(f,&nv);readall(f,&nt);readall(f,&s.base);
            s.kind=material(name);
            s.vert.resize(nv);s.tri.resize(nt);
            readall(f,s.vert.data(),nv);readall(f,s.tri.data(),nt);
        }
        readall(f,ids.data(),total);readall(f,skinned.data(),flex);
        readall(f,poses.data()+moving,total-moving);
        for(auto k:skinned)shapes[k].stream.resize(shapes[k].vert.size());
        for(auto &s:shapes){
            s.scene=rtcNewScene(device);
            s.mesh=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
            if(!s.stream.empty()){
                rtcSetSceneFlags(s.scene,RTC_SCENE_FLAG_DYNAMIC);
                rtcSetSceneBuildQuality(s.scene,RTC_BUILD_QUALITY_LOW);
                rtcSetGeometryBuildQuality(s.mesh,RTC_BUILD_QUALITY_REFIT);
            }
            rtcSetSharedGeometryBuffer(s.mesh,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,s.vert.data(),0,sizeof(Vertex),s.vert.size());
            rtcSetSharedGeometryBuffer(s.mesh,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,s.tri.data(),0,sizeof(Tri),s.tri.size());
            rtcCommitGeometry(s.mesh);
            rtcAttachGeometryByID(s.scene,s.mesh,0);
            rtcCommitScene(s.scene);
        }
        for(uint j=0;j<total;j++){
            auto inst=instances[j]=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_INSTANCE);
            rtcSetGeometryInstancedScene(inst,shapes[ids[j]].scene);
            if(j>=moving)pose(j);
            rtcAttachGeometryByID(scene,inst,j);
        }
    }
    void loadFrame(int frame){
        ifstream f("build/cache/"+to_string(frame)+".bin",ios::binary);
        readall(f,poses.data(),moving);
        for(auto k:skinned){
            auto &s=shapes[k];
            readall(f,s.stream.data(),s.stream.size());
            for(uint j=0;j<s.vert.size();j++){
                s.vert[j].p=s.stream[j][0];s.vert[j].n=s.stream[j][1];
            }
            rtcUpdateGeometryBuffer(s.mesh,RTC_BUFFER_TYPE_VERTEX,0);
            rtcCommitGeometry(s.mesh);rtcCommitScene(s.scene);
        }
        for(uint j=0;j<moving;j++)pose(j);
        rtcCommitScene(scene);
    }
    ~World(){
        rtcReleaseScene(scene);
        for(auto i:instances)rtcReleaseGeometry(i);
        for(auto &s:shapes){rtcReleaseGeometry(s.mesh);rtcReleaseScene(s.scene);}
        rtcReleaseDevice(device);
    }
};
