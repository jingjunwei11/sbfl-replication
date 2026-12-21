function draw
out='rendered';
if ~exist(out,'dir'),mkdir(out);end
loadcsv=@(k)readtable(fullfile('results',k+".csv"),"TextType","string");
a=loadcsv("sb_summary");
s=strings(0);
for j=[2 8]
    for i=1:height(a)
        s(end+1)=join([a.metric(i) string(a{i,j}) compose('%.2f',a{i,j+1}) string(a{i,j+2:j+5})]," & ");
    end
end
rows(out,'sb',s)
a=loadcsv("dx_summary");
s=strings(0);
for i=1:height(a)
    label=["普通","切片"];
    s(end+1)=join([label(a.mode(i)) a.metric(i) string(a{i,3:4}) compose('%.2f',a{i,5}) string(a{i,6:7}) compose('%.2f',a{i,8})]," & ");
end
rows(out,'dx',s)
a=loadcsv("dd_summary");b=loadcsv("dd_subject");
s=strings(0);
for m=["O" "J" "T" "D" "G"]
    x=a{a.metric==m & a.source=="matched",5:7};
    y=a{a.metric==m & a.source=="rerun",5:7};
    k=b.metric==m;
    h=sum(abs(b.refH(k)-b.hybrid(k))<1e-9);
    s(end+1)=join([m compose('%.3f',[x y]) string(h)]," & ");
end
rows(out,'dd',s)
a=loadcsv("pw");
s=strings(0);
for m=["O" "T" "D" "N" "GP"]
    x=a(a.metric==m,:);
    v=[];
    for n=["line" "line_line"]
        t=x(x.mode==n,:);
        v=[v mean(t.refExam) mean(t.exam) sum(abs(t.refExam-t.exam)<1e-9 & t.refWE==t.we)];
    end
    s(end+1)=join([m compose('%.4f',v(1:2)) string(v(3)) compose('%.4f',v(4:5)) string(v(6))]," & ");
end
rows(out,'pw',s)
% Literal aggregate values from the articles, independent of the replication.
s=strings(0);
for m=["O" "J"]
    d=loadcsv("dd_summary");
    s(end+1)=join(["DDMIN-LOC" m "0.19" compose('%.4f',d.hybrid(d.metric==m & d.source~="archive")')]," & ");
end
rows(out,'published',s)
x=a(a.metric=="O",:);
s=strings(0);
for i=1:2
    lab=["基线" "PWFL-L"]; orig=[.172 .170]; we=["10.8k" "10.7k"]; acc=["9.8" "11.5"];
    kind=["line" "line_line"]; u=x(x.mode==kind(i),:);
    s(end+1)=join([lab(i) acc(i) compose('%.3f',orig(i)) we(i) compose('%.4f',mean(u.exam)) compose('%.1f',mean(u.we))]," & ");
end
rows(out,'fse',s)
blue=[.10 .27 .43]; rust=[.66 .29 .14];
a=loadcsv("dx"); t=a(a.metric=="O" & a.mode==2,:);
f=figure('Visible','off','Color','w','Position',[50 50 450 265]);ax=axes(f);hold(ax,'on');
k=1:height(t);
plot(ax,[k;k],[t.origWE t.we]','-','Color',[.66 .66 .66],'LineWidth',1.3);
u=plot(ax,k,t.origWE,'o','Color',blue,'MarkerSize',7,'LineWidth',1.3);
v=plot(ax,k,t.we,'x','Color',rust,'MarkerSize',7,'LineWidth',1.5);
set(ax,'XTick',k,'XTickLabel',string([1 2 3 5:12]),'YTick',0:10:50,'XLim',[.4 11.6],'YLim',[-2 56]);
xlabel(ax,'TCAS mutant');ylabel(ax,'Wasted effort');
legend(ax,[u v],{'DX 2026','Replication'},'Location','northoutside','Orientation','horizontal','Box','off','FontSize',11);
finish(f,ax,out,'tcas')
t=b(b.metric=="O",:);
f=figure('Visible','off','Color','w','Position',[50 50 375 290]);ax=axes(f);hold(ax,'on');
plot(ax,[0 1],[0 1],'--','Color',[.45 .45 .45],'LineWidth',1);
plot(ax,t.refH,t.hybrid,'o','Color',blue,'MarkerSize',5,'LineWidth',1);
k=startsWith(t.subject,"8-B-bug-37890-");
plot(ax,t.refH(k),t.hybrid(k),'o','Color',rust,'MarkerFaceColor',rust,'MarkerSize',5);
text(ax,t.refH(k)-.03,t.hybrid(k)+.065,'8-B / 37890','Color',rust,'FontSize',11);
set(ax,'XTick',0:.2:1,'YTick',0:.2:1,'XLim',[0 1],'YLim',[0 1]);
xlabel(ax,'Archived EXAM');ylabel(ax,'Rerun EXAM');
finish(f,ax,out,'dd')
end
function rows(out,n,s)
fid=fopen(fullfile(out,[n '.tex']),'w','n','UTF-8');
for j=1:numel(s),fprintf(fid,'%s\n',char(s(j)+" \\"));end
fclose(fid);
end
function finish(f,ax,out,name)
set(ax,'FontName','Helvetica','FontSize',11.5,'Box','off','TickDir','out','LineWidth',.7);
exportgraphics(f,fullfile(out,[name '.pdf']),'ContentType','vector','BackgroundColor','white','Padding',3);
close(f)
end
