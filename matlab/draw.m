function draw
% Run in the project root with MATLAB R2025b.
out='rendered';if ~isfolder(out),mkdir(out);end
loadcsv=@(p)readtable(p,'TextType','string','VariableNamingRule','preserve');
blue=[0.08 .27 .45]; rust=[.68 .28 .13];
d=loadcsv('results/defects.csv');
f=figure('Visible','off','Color','w','Position',[0 0 430 315]);
ax=axes(f);hold(ax,'on')
set(ax,'XScale','log','YScale','log')
plot(ax,[1 1e5],[1 1e5],'-','Color',[.55 .55 .55],'LineWidth',.85);
for i=1:3
    choose={d.O==d.SB,d.O>d.SB,d.O<d.SB};colors={[.68 .69 .70],blue,rust};
    j=choose{i};scatter(ax,d.O(j),d.SB(j),15,colors{i},'filled');
end
text(ax,1.32,4700,'Closure-6','Color',rust,'FontSize',11)
set(ax,'XLim',[.85 50000],'YLim',[.85 50000],'XTick',10.^(0:4),'YTick',10.^(0:4));
xlabel(ax,'Ochiai rank');ylabel(ax,'SB rank');
finish(f,ax,out,'ranks')
d=loadcsv('results/slice.csv');
a=d(d.group=="EE1" & d.metric=="O" & d.mode=="line",:);
b=d(d.group=="EE1" & d.metric=="O" & d.mode=="checked",:);
assert(all(a.name==b.name))
f=figure('Visible','off','Color','w','Position',[0 0 440 298]);
ax=axes(f);hold(ax,'on')
y=1:height(a);
plot(ax,[a.we b.we]',[y;y],'-','Color',[.66 .67 .68],'LineWidth',1.1)
v=plot(ax,a.we,y,'o','Color',blue,'MarkerSize',6,'LineWidth',1.3);
w=plot(ax,b.we,y,'x','Color',rust,'MarkerSize',7,'LineWidth',1.35);
set(ax,'YTick',y,'YTickLabel',a.name,'YDir','reverse','YLim',[.35 11.6],'XLim',[-1.5 50]);
xlabel(ax,'Wasted effort (lines)')
legend(ax,[v,w],{'Line coverage','Dynamic slice'},'Location','northoutside','Orientation','horizontal','Box','off','FontSize',10);
finish(f,ax,out,'slice')
z=loadcsv('results/rank_summary.csv');
s=strings(0);
for i=1:6
    s(end+1)=join([z.corpus(i) z.metric(i) compose('%.2f',z.meanRank(i)) compose('%.1f',z.medianRank(i)) string([z.top1(i) z.top10(i)])]," & ");
end
rows(out,'sb',s)
t=loadcsv('results/slice_summary.csv');
s=strings(0);
for i=1:3
    for j=[i i+3 i+9]
        names=["普通","切片一","切片二"];
        s(end+1)=join([t.metric(j) names(1+(j>3)+(j>6)) string([t.first(j) t.five(j)]) compose('%.2f',t.we(j))]," & ");
    end
end
rows(out,'dx',s)
q=loadcsv('results/delta_summary.csv');
s=strings(0);
for i=1:5
    s(end+1)=join([q.metric(i) compose('%.3f',[q.stmt(i) q.hybrid(i) q.hybrid(i+10) q.hybrid(i+15)])]," & ");
end
rows(out,'dd',s)
t=loadcsv('results/archive.csv');
t=t(t.metric=="O" & t.scenario=="average",:);
s=strings(0);
for i=1:height(t)
    s(end+1)=join([t.variant(i) compose('%.1f',100*[t.top1(i) t.top5(i) t.top10(i)]) compose('%.3f',t.exam(i)) compose('%.1f',t.we(i)/1000)]," & ");
end
rows(out,'pw',s)
% Matched controls. Input files contain unrounded run outputs.
c=loadcsv('results/java_projects.csv');
s=strings(0);
for i=1:height(c)
    s(end+1)=join([c.project(i) string(c.versions(i)) compose('%.2f',[c.deltaRank(i) c.deltaPct(i) c.leaveOutRank(i)])]," & ");
end
rows(out,'projects',s)
c=loadcsv('results/factorial_summary.csv');
s=strings(0);
for i=1:height(c)
    s(end+1)=join([c.group(i)+"-"+c.metric(i) compose('%.2f',[c.common(i) c.failOnly(i) c.passOnly(i) c.both(i) c.interaction(i)])]," & ");
end
rows(out,'factorial',s)
c=loadcsv('results/pw_dose.csv');
s=strings(0);
for i=1:height(c)
    s(end+1)=join([string(c.prefixes(i)) compose('%.2f',[c.unweighted(i) c.recent(i) c.reverse(i)]) string([c.better(i) c.worse(i)])]," & ");
end
rows(out,'dose',s)
c=loadcsv('results/generator.csv');
x=0:.25:1;
f=figure('Visible','off','Color','w','Position',[0 0 436 275]);
ax=axes(f);hold(ax,'on')
plot(ax,x,mean(c{:,5:9},1),'-o','Color',blue,'LineWidth',1.35,'MarkerSize',6);
plot(ax,x,mean(c{:,10:14},1),'--s','Color',rust,'LineWidth',1.2,'MarkerSize',5);
set(ax,'XTick',x,'YTick',1:5,'XLim',[-.04 1.04],'YLim',[.9 5.4]);
xlabel(ax,'Predicate weight');ylabel(ax,'Mean rank')
legend(ax,{'DDMIN','Length-matched deletion'},'Location','northwest','Box','off','FontSize',10)
finish(f,ax,out,'predicate')
s=strings(0);
names=["括号","子串","编辑距离","子序列"];
for i=1:height(c)
    s(end+1)=join([names(i) string(c.seeds(i)) compose('%.2f',[c.originalF(i) c.randomF(i) c.d50(i) c.r50(i)])]," & ");
end
rows(out,'seeds',s)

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
