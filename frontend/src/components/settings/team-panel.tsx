import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { UserPlus } from 'lucide-react';

const MOCK_TEAM = [
  { id: '1', name: 'Ayonija Y.', email: 'ayonija@company.com', role: 'owner', avatar: 'AY', color: 'bg-violet-500/20 text-violet-400' },
  { id: '2', name: 'Rohan K.', email: 'rohan@company.com', role: 'reviewer', avatar: 'RK', color: 'bg-blue-500/20 text-blue-400' },
  { id: '3', name: 'Maya P.', email: 'maya@company.com', role: 'member', avatar: 'MP', color: 'bg-emerald-500/20 text-emerald-400' },
  { id: '4', name: 'Priya S.', email: 'priya@company.com', role: 'viewer', avatar: 'PS', color: 'bg-amber-500/20 text-amber-400' },
];

const ROLE_COLORS: Record<string, string> = {
  owner: 'border-violet-500/20 text-violet-400 bg-violet-500/10',
  admin: 'border-blue-500/20 text-blue-400 bg-blue-500/10',
  reviewer: 'border-amber-500/20 text-amber-400 bg-amber-500/10',
  member: 'border-slate-500/20 text-slate-400 bg-slate-500/10',
  viewer: 'border-slate-500/20 text-slate-400 bg-slate-500/10',
};

export function TeamPanel() {
  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button className="gap-2">
          <UserPlus className="h-4 w-4" /> Invite Member
        </Button>
      </div>
      <div className="space-y-2">
        {MOCK_TEAM.map(member => (
          <Card key={member.id}>
            <CardContent className="flex items-center gap-4 p-4">
              <div className={`flex h-9 w-9 items-center justify-center rounded-full text-sm font-bold ${member.color}`}>
                {member.avatar}
              </div>
              <div className="flex-1">
                <p className="text-sm font-medium text-foreground">{member.name}</p>
                <p className="text-xs text-muted-foreground">{member.email}</p>
              </div>
              <Badge variant="outline" className={`text-[10px] capitalize ${ROLE_COLORS[member.role]}`}>
                {member.role}
              </Badge>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
