import java.util.*;
import java.nio.file.*;
import java.io.*;
import java.util.stream.*;
import org.junit.runner.*;
import org.junit.runner.notification.*;
import jdk.internal.org.objectweb.asm.*;

public class Measure extends RunListener {
    static final BitSet seen = new BitSet();
    static PrintWriter log;
    static int counter=0;
    static boolean ok;
    public static void hit(int m){seen.set(m);}
    public void testStarted(Description d){seen.clear();ok=true;}
    public void testFailure(Failure f){ok=false;}
    public void testAssumptionFailure(Failure f){ok=false;}
    public void testFinished(Description d){
        log.println("T\t"+d.getClassName()+"::"+d.getMethodName()+"\t"+ok+"\t"+seen);
    }
    static void instrument(Path p) throws Exception {
        ClassReader cr=new ClassReader(Files.readAllBytes(p));
        ClassWriter cw=new ClassWriter(cr,ClassWriter.COMPUTE_MAXS);
        cr.accept(new ClassVisitor(Opcodes.ASM8,cw){
            public MethodVisitor visitMethod(int a,String name,String sig,String generic,String[] exc){
                MethodVisitor mv=super.visitMethod(a,name,sig,generic,exc);
                int id=counter++;
                return new MethodVisitor(Opcodes.ASM8,mv){
                    int min=Integer.MAX_VALUE,max=0;
                    public void visitCode(){
                        super.visitCode();
                        mv.visitLdcInsn(id);
                        mv.visitMethodInsn(Opcodes.INVOKESTATIC,"Measure","hit","(I)V",false);
                    }
                    public void visitLineNumber(int n,Label l){
                        min=Math.min(min,n);max=Math.max(max,n);super.visitLineNumber(n,l);
                    }
                    public void visitEnd(){
                        log.println("M\t"+id+"\t"+cr.getClassName()+"."+name+sig+"\t"+min+"\t"+max);
                        super.visitEnd();
                    }
                };
            }
        },0);
        Files.write(p,cw.toByteArray());
    }
    public static void main(String[] args)throws Exception{
        log=new PrintWriter(args[0]);
        for(Path file: Files.walk(Path.of("prod")).sorted().filter(p->p.toString().endsWith(".class")).collect(Collectors.toList()))instrument(file);
        if(args.length>1){
            JUnitCore core=new JUnitCore();core.addListener(new Measure());
            for(String cls:Files.readAllLines(Path.of("tests.txt"))){
                try{core.run(Class.forName(cls));}catch(Throwable e){log.println("E\t"+cls+"\t"+e);}
            }
        }
        log.close(); System.exit(0);
    }
}
