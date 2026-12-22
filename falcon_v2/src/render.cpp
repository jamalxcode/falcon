// Falcon v2. Run from falcon_v2 after export.py. Writes lossless RGB frames.
#include "shade.hpp"
#include <filesystem>
namespace fs=std::filesystem;
using Clock=std::chrono::steady_clock;
float tone(float x){
    x=max(0.f,x);
    float v=sat(x*(2.51f*x+.03f)/(x*(2.43f*x+.59f)+.14f));
    return sqrtf(v)*(.97f+.03f*v);
}
V grade(V rgb){
    float mid=dot(rgb,{.26,.61,.13});
    V c=mix(rgb,V{mid,mid,mid},.095f);
    return {tone(c.x),tone(c.y),tone(c.z)};
}
struct Wind {
    // Sand streamers seeded along exposed crests. Surface distances clip
    // particles against foreground objects. Winds increase near the chase.
    struct Grain{V pos;float life,scale;};
    vector<Grain> grains;
    Wind(){
        ifstream f("build/cache/dust.bin",ios::binary);
        if(!f)throw runtime_error("Missing dust cache");
        uint n;readall(f,&n);grains.resize(n);readall(f,grains.data(),n);
    }
    void render(vector<Pixel>& image,int w,int h,const Camera& cam)const{
        for(auto &g:grains){
            float age=fract(g.life+cam.time*g.scale);
            V pt=g.pos+V{1.8f*age,.35f*age,(.34f+.14f*g.life)*age*(1-age)};
            V d=pt-cam.origin;
            float view=dot(d,cam.forward());
            if(view<.35f||view>100.f)continue;
            V xy=cam.project(pt);
            if(abs(xy.x)>1.02f||abs(xy.y)>.58f)continue;
            float distance=norm(d);
            float scale=w/(4*distance*cam.radius());
            float radius=clamp(scale*.002f,.58f,2.2f);
            float strength=.62f*smooth(100,6,distance)*age*(1-age)*4*sat(scale*.007f);
            float x=(1+xy.x)*w*.5f,y=(h-w*xy.y)*.5f;
            int ir=int(radius+1);
            for(int j=max(0,(int)y-ir);j<=min(h-1,(int)y+ir);j++)
                for(int i=max(0,(int)x-ir);i<=min(w-1,(int)x+ir);i++){
                    Pixel &px=image[j*w+i];
                    if(px.depth<distance)continue;
                    float alpha=strength*sat(1-(sq(i+.5f-x)+sq(j+.5f-y))/sq(radius));
                    px.color=mix(px.color,V{1.36,.94,.44},alpha);
                }
        }
    }
};
struct Renderer {
    int w,h;
    World world;
    Wind wind;
    vector<Pixel> buf;
    vector<unsigned char> out;
    Renderer(int width):w(width),h(w*9/16),buf(w*h),out(w*h*3){}
    void expose(int i){
        auto &cam=world.cameras[i];
        float r=cam.radius(),pitch=4*r/w;
        V up=cam.up(),right=cam.right(),fwd=cam.forward();
        #pragma omp parallel for schedule(dynamic,3)
        for(int y=0;y<h;y++){
            float b=(h-2*y-1)*r/w;
            for(int x=0;x<w;x++){
                float a=(2*x+1-w)*r/w;
                float q=a*a+b*b;
                V d=fwd*(1-2*q)+(right*a+up*b)*(2*sqrtf(max(0.f,1-q)));
                buf[y*w+x]=trace(world,cam,d,pitch,3u*(y*w+x));
            }
        }
        wind.render(buf,w,h,cam);
    }
    void finish(int i){
        const Camera &cam=world.cameras[i];
        const Camera &prev=world.cameras[max(0,i-1)];
        float r=cam.radius(),time=cam.time;
        float lock=smooth(12.47,13.18,time)*smooth(18.91,18.09,time);
        float iris=1+1.68f*smooth(1.02,1.24,time)*smooth(1.97,1.26,time);
        float mask=smooth(17.03,17.19,time)*smooth(17.35,17.19,time);
        V target=cam.project(cam.prey);
        V sun=cam.project(cam.origin+cam.sun);
        float sunlit=smooth(0,.57,dot(cam.sun,cam.forward()));
        V fwd=cam.forward(),up=cam.up(),right=cam.right();
        float shutter=.36f-.23f*smooth(18.75,19.23,time)*smooth(19.9,19.57,time);
        #pragma omp parallel for schedule(dynamic,6)
        for(int j=0;j<h;j++){
            float y=(h-1-2*j)/float(w);
            for(int k=0;k<w;k++){
                int at=j*w+k;
                const Pixel &px=buf[at];
                float x=(2*k+1-w)/float(w);
                float q=x*x+y*y;
                float attention=lock*smooth(.098,.014,sq(x-target.x)+sq(y-target.y));
                float blur=abs(1/px.depth-cam.focus)*(.00125f*w);
                if(time>8.8f&&time<11.45f)blur*=.29f;
                blur=clamp(blur+lock*(1-attention)*.00128f*w,0.f,w*.014f);
                // Semitransparent nictitating membrane crosses sideways.
                float membrane=mask>0?smooth(x-.19f,x+.14f,mask*2.6f-1.28f):0.f;
                blur+=membrane*.0014f*w;
                V c=px.color;
                V shift{};
                if(cam.speed>1.5f&&px.depth>1.f&&cam.lid<.9f&&r>.085f){
                    float s=r*r*q;
                    V d=fwd*(1-2*s)+(right*x+up*y)*(2*r*sqrtf(max(0.f,1-s)));
                    V a=prev.project(cam.origin+d*px.depth);
                    shift=(a-V{x,y,0})*(w*.5f*shutter);
                    shift=shift*min(1.f,w*.023f/(.0001f+norm(shift)));
                    if(attention>0)shift=shift*(1-attention*.85f);
                    if(time>12.5f && time<19.4f &&
                        abs(px.depth-norm(cam.prey-cam.origin))<.60f)
                        shift=shift*.08f;
                }
                float amount=blur+.32f*norm(shift);
                if(amount>.43f){
                    float weight=1;
                    int taps=clamp(int(amount*1.7f+3),4,23);
                    for(int z=0;z<taps;z++){
                        float t=(z+.5f)/taps;
                        float radius=blur*sqrtf(t);
                        float theta=z*2.399963f;
                        float line=(t-.5f);
                        int xx=clamp((int)(k+.5f+radius*cosf(theta)+line*shift.x),0,w-1);
                        int yy=clamp((int)(j+.5f+radius*sinf(theta)-line*shift.y),0,h-1);
                        const Pixel& sample=buf[xx+yy*w];
                        float a=sample.depth>px.depth*.58f?1.f:.18f;
                        c=c+sample.color*a;weight+=a;
                    }
                    c=c/weight;
                }
                if(amount<1.f){
                    // Suppress subpixel sparkle on beard hairs and the cotton weave.
                    float mw=.11f*smooth(1,.36,amount)*smooth(12,1,px.depth);
                    if(j>0&&j<h-1&&k>0&&k<w-1)
                        c=mix(c,(buf[at-1].color+buf[at+1].color+buf[at-w].color+buf[at+w].color)*.25f,mw*3.9f);
                }
                c=c*(1+.13f*attention);
                float flare=sunlit*expf(-5.8f*(sq(x-sun.x)+sq(y-sun.y)));
                c=c+V{.11,.062,.026}*flare;
                c=mix(c,V{.44,.50,.56},membrane*.24f);
                if(cam.lid>0){
                    float edge=1.35f*(1-cam.lid)-.25f*x*x*(1-cam.lid*.3f)-.12f*cam.lid;
                    c=c*smooth(-.095,.095,edge-abs(1.778f*y-.10f*cam.lid));
                }
                float exposure=iris*(.78f-.14f*q)*smooth(1,.887,cam.hood);
                c=grade(c*exposure);
                float grain=(rand01(at+i*10964831u)-.5f)*.011f*sat(exposure*3);
                auto byte=[&](float f){return (unsigned char)(255*sat(f+grain)+.5f);};
                out[3*at]=byte(c.x);out[3*at+1]=byte(c.y);out[3*at+2]=byte(c.z);
            }
        }
    }
    void render(int i){
        auto begin=Clock::now();
        string frame="build/f"+to_string(w)+"/"+to_string(i+10000)+".ppm";
        if(fs::exists(frame)&&fs::file_size(frame)>out.size())return;
        if(world.cameras[i].hood>=.999f)fill(out.begin(),out.end(),0);
        else{world.loadFrame(i);expose(i);finish(i);}
        ofstream file(frame+".tmp",ios::binary);
        file<<"P6\n"<<w<<" "<<h<<"\n255\n";
        file.write((char*)out.data(),out.size());file.close();
        if(!file)throw runtime_error("Cannot save "+frame);
        fs::rename(frame+".tmp",frame);
        cerr<<"Frame "<<i<<" in "<<chrono::duration<double>(Clock::now()-begin).count()<<"s"<<endl;
    }
};
int main(int argc,char**argv){
    if(argc<2)return 1;
    int width=stoi(argv[1]);
    if(width<160||width>7680||width%16)return 2;
    fs::create_directories("build/f"+to_string(width));
    Renderer film(width);
    if(argc==2)for(int i=0;i<900;i++)film.render(i);
    else for(int a=2;a<argc;a++){
        int i=stoi(argv[a]);
        if(i<0||i>=900)return 3;
        film.render(i);
    }
}
