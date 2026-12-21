import java.util.*;
import java.nio.file.*;
import java.lang.reflect.*;
import jdk.internal.org.objectweb.asm.*;
public class TcasTrace extends ClassLoader{
 static StringBuilder trace=new StringBuilder();
 public static void hit(String s){trace.append(s).append(" ");}
 Class<?> load(String name)throws Exception{
    ClassReader r=new ClassReader(Files.readAllBytes(Path.of(name+".class")));
    if(name.endsWith("Altered")){
        Set<Integer> pool=new TreeSet<>();
        r.accept(new ClassVisitor(Opcodes.ASM8){
          public MethodVisitor visitMethod(int a,String n,String d,String s,String[] e){
            return new MethodVisitor(Opcodes.ASM8){
              public void visitLineNumber(int i,Label l){pool.add(i);}
            };
          }
        },0);
        System.out.println("#"+name+pool);
    }
    ClassWriter w=new ClassWriter(r,ClassWriter.COMPUTE_FRAMES);
    r.accept(new ClassVisitor(Opcodes.ASM8,w){
      public MethodVisitor visitMethod(int a,String n,String d,String s,String[] e){
        MethodVisitor m=super.visitMethod(a,n,d,s,e);
        if(n.equals("<init>"))return m;
        if(n.equals("<clinit>"))return new MethodVisitor(Opcodes.ASM8,m){
          public void visitLineNumber(int i,Label l){
            super.visitLineNumber(i,l);mv.visitLdcInsn("I"+i);mv.visitMethodInsn(Opcodes.INVOKESTATIC,"TcasTrace","hit","(Ljava/lang/String;)V",false);
          }
        };
        return new MethodVisitor(Opcodes.ASM8,m){
          void log(String s){mv.visitLdcInsn(s);mv.visitMethodInsn(Opcodes.INVOKESTATIC,"TcasTrace","hit","(Ljava/lang/String;)V",false);}
          public void visitCode(){super.visitCode();log("E");}
          public void visitLineNumber(int i,Label l){super.visitLineNumber(i,l);log("L"+i);}
          public void visitFieldInsn(int op,String own,String field,String desc){
            log((op==Opcodes.GETSTATIC?"G":"P")+field);super.visitFieldInsn(op,own,field,desc);
          }
          public void visitVarInsn(int op,int i){log((op==Opcodes.ILOAD?"R":"W")+i);super.visitVarInsn(op,i);}
          public void visitInsn(int op){
            if(op==Opcodes.IRETURN||op==Opcodes.RETURN)log("X");
            super.visitInsn(op);
          }
        };
      }
    },0);
    byte[] data=w.toByteArray();return defineClass(name,data,0,data.length);
 }
 public static void main(String[] args)throws Exception{
    TcasTrace loader=new TcasTrace();
    Class<?>[] types=new Class<?>[12];Arrays.fill(types,int.class);
    for(String l:Files.readAllLines(Path.of("inputs"))){
      String[] parts=l.split(" ");
      loader=new TcasTrace(); Class<?> c=null;
      if(c==null)c=loader.load(parts[0]);
      trace.setLength(0);
      Object[] values=Arrays.stream(parts[1].split(",")).map(Integer::valueOf).toArray();
      c.getMethod("testMe",types).invoke(null,values);
      System.out.println(c.getField(parts[2]).get(null)+" "+trace);
    }
 }
}
