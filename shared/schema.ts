import { sql } from "drizzle-orm";
import { pgTable, text, varchar, real, integer, timestamp } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";

export const searches = pgTable("searches", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  query: text("query").notNull(),
  location: text("location").notNull(),
  results: text("results").notNull(), // JSON string of search results
  createdAt: timestamp("created_at").notNull().default(sql`now()`),
});

export const businesses = pgTable("businesses", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  name: text("name").notNull(),
  address: text("address").notNull(),
  latitude: real("latitude").notNull(),
  longitude: real("longitude").notNull(),
  rating: real("rating"),
  reviewCount: integer("review_count"),
  description: text("description"),
  priceLevel: text("price_level"),
  phoneNumber: text("phone_number"),
  website: text("website"),
  openingHours: text("opening_hours"), // JSON string
  distance: real("distance"), // in miles
  matchStatus: text("match_status").$type<'verified_match' | 'no_match' | 'limited_info'>(),
  confidence: integer("confidence"), // 0-100
  matchReasoning: text("match_reasoning"),
  lastAnalyzed: timestamp("last_analyzed"),
  createdAt: timestamp("created_at").notNull().default(sql`now()`),
});

export const insertSearchSchema = createInsertSchema(searches).omit({
  id: true,
  createdAt: true,
});

export const insertBusinessSchema = createInsertSchema(businesses).omit({
  id: true,
  createdAt: true,
});

export type InsertSearch = z.infer<typeof insertSearchSchema>;
export type Search = typeof searches.$inferSelect;
export type InsertBusiness = z.infer<typeof insertBusinessSchema>;
export type Business = typeof businesses.$inferSelect;

// API Response types
export type SearchRequest = {
  query: string;
  latitude?: number;
  longitude?: number;
};

export type SearchResponse = {
  businesses: Business[];
  query: string;
  location: string;
  totalResults: number;
};

export type GeolocationResponse = {
  latitude: number;
  longitude: number;
  address: string;
};
