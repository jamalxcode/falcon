#pragma once
// Subset of the Embree 4 C interface used by the film. Prefer the system headers
// on development machines. The runtime-only layout is x86_64, one instance level.
#if __has_include(<embree4/rtcore.h>)
#include <embree4/rtcore.h>
#else
#include <cstddef>
using RTCDevice = void*;
using RTCGeometry = void*;
using RTCScene = void*;
struct alignas(16) RTCRay {
    float ox,oy,oz,tnear,dx,dy,dz,time,tfar;
    unsigned mask,id,flags;
};
struct alignas(16) RTCHit {
    float nx,ny,nz,u,v;
    unsigned primID,geomID,instID[1],padding[16];
};
struct RTCRayHit {RTCRay ray; RTCHit hit;};
enum : unsigned {
    RTC_GEOMETRY_TYPE_TRIANGLE=0, RTC_GEOMETRY_TYPE_INSTANCE=121,
    RTC_FORMAT_FLOAT3=0x9003, RTC_FORMAT_UINT3=0x5003,
    RTC_FORMAT_FLOAT3X4_ROW_MAJOR=0x9134,
    RTC_BUILD_QUALITY_LOW=0,RTC_BUILD_QUALITY_REFIT=3,
    RTC_BUFFER_TYPE_INDEX=0,RTC_BUFFER_TYPE_VERTEX=1,RTC_SCENE_FLAG_DYNAMIC=1
};
extern "C" {
RTCDevice rtcNewDevice(const char*);
void rtcSetDeviceErrorFunction(RTCDevice,void(*)(void*,int,const char*),void*);
RTCScene rtcNewScene(RTCDevice);
RTCGeometry rtcNewGeometry(RTCDevice,unsigned);
void rtcSetSceneBuildQuality(RTCScene,unsigned);
void rtcSetSceneFlags(RTCScene,unsigned);
void rtcSetGeometryBuildQuality(RTCGeometry,unsigned);
void rtcSetSharedGeometryBuffer(RTCGeometry,unsigned,unsigned,unsigned,const void*,size_t,size_t,size_t);
void rtcUpdateGeometryBuffer(RTCGeometry,unsigned,unsigned);
void rtcSetGeometryInstancedScene(RTCGeometry,RTCScene);
void rtcSetGeometryTransform(RTCGeometry,unsigned,unsigned,const void*);
void rtcCommitGeometry(RTCGeometry);
void rtcAttachGeometryByID(RTCScene,RTCGeometry,unsigned);
void rtcCommitScene(RTCScene);
void rtcIntersect1(RTCScene,RTCRayHit*,void*);
void rtcOccluded1(RTCScene,RTCRay*,void*);
void rtcDisableGeometry(RTCGeometry);
void rtcEnableGeometry(RTCGeometry);
void rtcReleaseGeometry(RTCGeometry);
void rtcReleaseScene(RTCScene);
void rtcReleaseDevice(RTCDevice);
}
using RTCError=int;
#endif
